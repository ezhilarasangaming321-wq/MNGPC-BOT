import base64
import json
import os
import re
from collections import defaultdict, deque
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Optional

import aiohttp
import discord
from discord.ext import commands
from dotenv import load_dotenv
from google import genai
from google.genai import types
from openai import OpenAI

load_dotenv()

DISCORD_TOKEN = os.environ["AI_BOT_TOKEN"]
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

ALLOWED_CHANNEL_NAMES = {"│・ᴀɪ-ᴄʜᴀᴛ", "│・ɪᴍᴀɢᴇ-ɢᴇɴ", "│・ᴛᴏᴋᴇɴ-ᴜꜱᴀɢᴇ"}
CHAT_CHANNEL_NAMES = {"│・ᴀɪ-ᴄʜᴀᴛ"}
IMAGE_CHANNEL_NAMES = {"│・ɪᴍᴀɢᴇ-ɢᴇɴ"}
USAGE_CHANNEL_NAMES = {"│・ᴛᴏᴋᴇɴ-ᴜꜱᴀɢᴇ"}

MAX_HISTORY_TURNS = 12
DAILY_IMAGE_LIMIT_PER_USER = 5
USAGE_FILE = Path("usage_state.json")

RESET_PHRASES = (
    "முதல் இருந்து",
    "பர்ஸ்ட்ல இருந்து",
    "first la irundhu",
    "reset",
    "new chat",
    "புதுசா ஆரம்பி",
)

IMAGE_TRIGGER_KEYWORDS = (
    "image",
    "img",
    "generate",
    "gen",
    "edit",
    "draw",
    "create",
    "poster",
    "banner",
    "thumbnail",
    "logo",
    "wallpaper",
    "background",
    "bg",
    "remove",
    "upscale",
    "படம்",
    "இமேஜ்",
    "மாற்று",
    "வரை",
)

gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

user_memories: dict[int, deque] = defaultdict(lambda: deque(maxlen=MAX_HISTORY_TURNS * 2))


def today_key() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def load_usage() -> dict:
    if not USAGE_FILE.exists():
        return {"date": today_key(), "users": {}, "totals": {"gemini": 0, "openai": 0}}
    try:
        data = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
    except Exception:
        data = {"date": today_key(), "users": {}, "totals": {"gemini": 0, "openai": 0}}
    if data.get("date") != today_key():
        data = {"date": today_key(), "users": {}, "totals": {"gemini": 0, "openai": 0}}
    data.setdefault("users", {})
    data.setdefault("totals", {"gemini": 0, "openai": 0})
    return data


def save_usage(data: dict) -> None:
    USAGE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_user_image_usage(user_id: int) -> int:
    data = load_usage()
    return int(data["users"].get(str(user_id), 0))


def increment_image_usage(user_id: int, provider: str) -> tuple[int, int]:
    data = load_usage()
    uid = str(user_id)
    data["users"][uid] = int(data["users"].get(uid, 0)) + 1
    data["totals"][provider] = int(data["totals"].get(provider, 0)) + 1
    save_usage(data)
    return data["users"][uid], DAILY_IMAGE_LIMIT_PER_USER


def build_usage_report(requester_id: int, requester_name: str) -> str:
    data = load_usage()
    totals = data.get("totals", {})
    gemini_total = int(totals.get("gemini", 0))
    openai_total = int(totals.get("openai", 0))
    user_used = int(data.get("users", {}).get(str(requester_id), 0))
    return (
        f"📊 **Token / Image Usage ({data.get('date', today_key())} UTC)**\n"
        f"• **{requester_name}**: **{user_used}/{DAILY_IMAGE_LIMIT_PER_USER}** images today\n"
        f"• **Gemini total**: **{gemini_total}**\n"
        f"• **OpenAI total**: **{openai_total}**\n"
        f"• **Keys configured**: Gemini=`{bool(GEMINI_API_KEY)}`, OpenAI=`{bool(OPENAI_API_KEY)}`"
    )


def get_channel_mode(channel: discord.abc.GuildChannel) -> Optional[str]:
    if not isinstance(channel, discord.TextChannel):
        return None
    name = channel.name.strip().lower()
    if name in CHAT_CHANNEL_NAMES:
        return "chat"
    if name in IMAGE_CHANNEL_NAMES:
        return "image"
    if name in USAGE_CHANNEL_NAMES:
        return "usage"
    return None


def wants_reset(content: str) -> bool:
    low = content.strip().lower()
    return any(p in low for p in RESET_PHRASES)


def has_image_url(text: str) -> bool:
    return bool(re.search(r"https?://\S+\.(?:png|jpe?g|webp|gif)", text, re.I))


def classify_image_intent_heuristic(text: str, has_attachment: bool) -> bool:
    if has_attachment or has_image_url(text):
        return True
    low = text.lower()
    return any(k in low for k in IMAGE_TRIGGER_KEYWORDS)


async def scan_image_intent_with_openai(text: str, has_attachment: bool) -> bool:
    """OpenAI API scan: TRUE if the user wants image generation/editing, FALSE for normal chat."""
    if not openai_client:
        return classify_image_intent_heuristic(text, has_attachment)

    try:
        resp = openai_client.responses.create(
            model="gpt-4.1-mini",
            input=[
                {
                    "role": "system",
                    "content": (
                        "Classify if the user message inside an image channel requests generating or editing an image. "
                        "Reply ONLY with YES or NO."
                    ),
                },
                {
                    "role": "user",
                    "content": f"has_attachment={has_attachment}\nmessage={text}",
                },
            ],
        )
        verdict = (resp.output_text or "").strip().upper()
        if verdict.startswith("YES"):
            return True
        if verdict.startswith("NO"):
            return False
    except Exception:
        pass
    return classify_image_intent_heuristic(text, has_attachment)


async def chatgpt_image_bar_reply(display_name: str, text: str) -> str:
    """OpenAI (ChatGPT) normal reply inside the image bar, guiding normal chat users."""
    guidance = (
        "இது Image Generation / Edit bar (`image-gen`). Image உருவாக்கவோ edit பண்ணவோ prompt + reference image கொடுங்க. "
        "சாதாரண AI chat வேணும்னா `#│・ᴀɪ-ᴄʜᴀᴛ` சேனலுக்கு போங்க."
    )
    if not openai_client:
        return f"**{display_name}**, வணக்கம்! {guidance}"

    try:
        resp = openai_client.responses.create(
            model="gpt-4.1-mini",
            input=[
                {
                    "role": "system",
                    "content": (
                        "நீ MNGPC ECE Discord server-ன் Image Bar ChatGPT assistant. "
                        "பயனர் பெயரைக் குறிப்பிட்டு இயல்பாகவும் சுருக்கமாகவும் தமிழில்/Tanglish-ல் பதில் சொல். "
                        "இது Image Generation bar என்றும், prompt + reference image கொடுத்தால் உருவாக்கலாம் என்றும், "
                        "normal AI chat-க்கு #│・ᴀɪ-ᴄʜᴀᴛ சேனலுக்கு போகலாம் என்றும் தெளிவாகச் சொல்."
                    ),
                },
                {"role": "user", "content": f"{display_name}: {text}"},
            ],
        )
        out = (resp.output_text or "").strip()
        return out or f"**{display_name}**, வணக்கம்! {guidance}"
    except Exception:
        return f"**{display_name}**, வணக்கம்! {guidance}"


async def download_image_bytes(url: str) -> tuple[bytes, str]:
    async with aiohttp.ClientSession() as session:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
            resp.raise_for_status()
            mime = resp.headers.get("Content-Type", "image/png").split(";")[0]
            return await resp.read(), mime


async def run_gemini_image(prompt: str, image_url: Optional[str]) -> tuple[bytes, str]:
    if not gemini_client:
        raise RuntimeError("GEMINI_API_KEY GitHub Secret-ல செட் ஆகல.")

    contents = []
    if image_url:
        img_bytes, mime = await download_image_bytes(image_url)
        contents.append(types.Part.from_bytes(data=img_bytes, mime_type=mime))
    contents.append(prompt)

    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash-image",
        contents=contents,
        config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
    )

    for cand in response.candidates or []:
        for part in cand.content.parts or []:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                return part.inline_data.data, "edited_gemini.png"
    raise RuntimeError("Gemini image response-ல image data வரல.")


async def run_openai_image(prompt: str, image_url: Optional[str]) -> tuple[bytes, str]:
    if not openai_client:
        raise RuntimeError("OPENAI_API_KEY GitHub Secret-ல செட் ஆகல.")

    if image_url:
        img_bytes, _ = await download_image_bytes(image_url)
        bio = BytesIO(img_bytes)
        bio.name = "input.png"
        result = openai_client.images.edit(
            model="gpt-image-1",
            image=bio,
            prompt=prompt,
            size="1024x1024",
        )
    else:
        result = openai_client.images.generate(
            model="gpt-image-1",
            prompt=prompt,
            size="1024x1024",
        )

    b64_data = result.data[0].b64_json
    return base64.b64decode(b64_data), "edited_openai.png"


class ImageConfigModal(discord.ui.Modal, title="Image Edit / Generation Details"):
    image_url_input = discord.ui.TextInput(
        label="Reference Image URL (Generate மட்டும்னா blank)",
        placeholder="https://... அல்லது முன்னாடி அனுப்பின image auto-fill ஆகும்",
        required=False,
    )
    software_input = discord.ui.TextInput(
        label="Software / Workflow",
        placeholder="Photoshop, Photopea, Lightroom, Thumbnail, Banner...",
        required=True,
        max_length=80,
    )
    prompt_input = discord.ui.TextInput(
        label="Prompt",
        style=discord.TextStyle.paragraph,
        placeholder="என்ன image / edit வேணும்னு எழுதுங்க...",
        required=True,
        max_length=800,
    )

    def __init__(self, target_user_id: int, provider: str, default_url: str = ""):
        super().__init__()
        self.target_user_id = target_user_id
        self.provider = provider
        if default_url:
            self.image_url_input.default = default_url

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.user.id != self.target_user_id:
            await interaction.response.send_message("இது உங்க session இல்ல.", ephemeral=True)
            return

        used, limit = get_user_image_usage(interaction.user.id)
        if used >= limit:
            await interaction.response.send_message(
                f"**{interaction.user.display_name}**, இன்னைக்கான image limit முடிஞ்சிருச்சு (**{used}/{limit}**).",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            f"⏳ **{interaction.user.display_name}**, **{self.provider.upper()}** மூலம் image ரெடி பண்ணிட்டிருக்கோம்...",
        )
        loading_msg = await interaction.original_response()

        image_url = self.image_url_input.value.strip() or None
        software = self.software_input.value.strip()
        final_prompt = f"[{software} workflow] {self.prompt_input.value.strip()}"

        try:
            async with interaction.channel.typing():
                if self.provider == "gemini":
                    img_bytes, filename = await run_gemini_image(final_prompt, image_url)
                else:
                    img_bytes, filename = await run_openai_image(final_prompt, image_url)

            new_used, limit = increment_image_usage(interaction.user.id, self.provider)
            file = discord.File(BytesIO(img_bytes), filename=filename)

            await loading_msg.edit(
                content=(
                    f"✅ **{interaction.user.display_name}**, **{software}** style-ல "
                    f"**{self.provider.upper()}** image ரெடி!\n"
                    f"📊 Usage: **{new_used}/{limit}** (today)"
                )
            )
            await interaction.channel.send(file=file)
            await interaction.channel.send(
                f"💡 **{interaction.user.display_name}**, இன்னொரு image உருவாக்கணும்னா இங்கேயே prompt/image அனுப்பி "
                f"dropdown-ல AI engine select பண்ணுங்க (slash command தேவையில்லை)."
            )
        except Exception as e:
            await loading_msg.edit(
                content=f"❌ **{interaction.user.display_name}**, image process பண்ணும்போது error: `{e}`"
            )


class ProviderSelect(discord.ui.Select):
    def __init__(self, target_user_id: int, default_url: str = ""):
        self.target_user_id = target_user_id
        self.default_url = default_url
        options = [
            discord.SelectOption(
                label="Gemini API",
                value="gemini",
                description="Google Gemini image edit / generation",
                emoji="✨",
            ),
            discord.SelectOption(
                label="OpenAI API",
                value="openai",
                description="OpenAI image edit / generation",
                emoji="🤖",
            ),
        ]
        super().__init__(
            placeholder="எந்த software/AI engine-ல image edit/generate பண்ணணும்?",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.target_user_id:
            await interaction.response.send_message("இது உங்க dropdown இல்ல.", ephemeral=True)
            return
        await interaction.response.send_modal(
            ImageConfigModal(
                target_user_id=self.target_user_id,
                provider=self.values[0],
                default_url=self.default_url,
            )
        )


class ImageWorkflowView(discord.ui.View):
    def __init__(self, target_user_id: int, default_url: str = ""):
        super().__init__(timeout=300)
        self.add_item(ProviderSelect(target_user_id=target_user_id, default_url=default_url))


intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"AI Helper Bot online: {bot.user}")


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot or not message.guild:
        return

    mode = get_channel_mode(message.channel)
    if mode is None:
        return

    user_id = message.author.id
    display_name = message.author.display_name
    content = message.content.strip()
    attachment_url = message.attachments[0].url if message.attachments else ""

    if mode == "usage":
        await message.reply(build_usage_report(user_id, display_name))
        return

    if mode == "image":
        async with message.channel.typing():
            is_img_request = await scan_image_intent_with_openai(content, bool(attachment_url))

        if is_img_request:
            used, limit = get_user_image_usage(user_id)
            await message.reply(
                content=(
                    f"**{display_name}**, image edit/generation trigger detected! "
                    f"கீழே உள்ள dropdown-ல **Gemini API** அல்லது **OpenAI API** select பண்ணி "
                    f"software & prompt கொடுங்க.\n📊 Usage: **{used}/{limit}** (today)"
                ),
                view=ImageWorkflowView(target_user_id=user_id, default_url=attachment_url),
            )
        else:
            async with message.channel.typing():
                reply = await chatgpt_image_bar_reply(display_name, content or "hi")
            await message.reply(reply)
        return

    if not content:
        return

    if wants_reset(content):
        user_memories.pop(user_id, None)
        await message.reply(f"**{display_name}**, சரிங்க — முதல் இருந்து புதுசா பேச ஆரம்பிக்கலாம்!")
        return

    if not gemini_client:
        await message.reply(f"**{display_name}**, `GEMINI_API_KEY` configure ஆகல.")
        return

    history = user_memories[user_id]
    history.append({"role": "user", "text": f"{display_name}: {content}"})

    contents = [
        types.Content(role=item["role"], parts=[types.Part.from_text(text=item["text"])])
        for item in history
    ]

    async with message.channel.typing():
        try:
            response = gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=(
                        "நீ MNGPC ECE AI Helper. எப்போதும் சம்பந்தப்பட்ட நபரின் பெயரைக் குறிப்பிட்டு பதில் சொல். "
                        "மற்ற பயனர்களின் உரையாடலைக் கலக்காதே."
                    ),
                    temperature=0.5,
                ),
            )
            reply_text = (response.text or "பதில் உருவாக்க முடியல.").strip()
        except Exception as e:
            reply_text = f"Error: {e}"

    history.append({"role": "model", "text": reply_text})

    final_msg = f"**{display_name}**, {reply_text}"
    for i in range(0, len(final_msg), 1900):
        chunk = final_msg[i : i + 1900]
        await (message.reply(chunk) if i == 0 else message.channel.send(chunk))


bot.run(DISCORD_TOKEN)
