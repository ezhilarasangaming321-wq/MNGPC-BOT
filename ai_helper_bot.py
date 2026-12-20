import asyncio
import base64
import json
import os
import re
import traceback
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

load_dotenv()

DISCORD_TOKEN = os.environ["AI_BOT_TOKEN"]
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

CHAT_MODEL = "gemini-3.5-flash-lite"
GEMINI_IMAGE_MODEL = "gemini-2.5-flash-image"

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
    "generating",
    "gen",
    "edit",
    "editing",
    "replace",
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
    "rose",
    "flower",
    "படம்",
    "இமேஜ்",
    "மாற்று",
    "வரை",
)

gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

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
        f"• **Chat model**: `{CHAT_MODEL}`"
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


def is_image_request(text: str, has_attachment: bool) -> bool:
    if has_attachment or has_image_url(text):
        return True
    low = text.lower()
    return any(k in low for k in IMAGE_TRIGGER_KEYWORDS)


def extract_attachment_url(message: discord.Message) -> str:
    for att in message.attachments or []:
        ct = (att.content_type or "").lower()
        if ct.startswith("image/") or re.search(r"\.(?:png|jpe?g|webp|gif)$", att.filename or "", re.I):
            return att.url
    return message.attachments[0].url if message.attachments else ""


async def build_image_bar_welcome(display_name: str, text: str) -> str:
    # Keep this deterministic: a greeting must never depend on an external model call.
    return (
        f"வணக்கம் **{display_name}**! 👋\n"
        "இந்த channel **Image Generation / Editing**-க்காக மட்டும்.\n"
        "படம் உருவாக்க prompt அனுப்புங்க அல்லது edit செய்ய reference image upload பண்ணுங்க.\n"
        "சாதாரண chat / கேள்விகளுக்கு **#│・ᴀɪ-ᴄʜᴀᴛ** channel-க்கு செல்லுங்கள்."
    )


def extract_urls(text: str) -> list[str]:
    return re.findall(r"https?://[^\s<>]+", text or "", flags=re.IGNORECASE)


def has_image_url(text: str) -> bool:
    # Include CDN URLs with query strings or no file extension. The downloader
    # validates Content-Type before sending the bytes to an image API.
    return bool(extract_urls(text))


def is_image_request(text: str, has_attachment: bool) -> bool:
    if has_attachment or has_image_url(text):
        return True
    low = (text or "").casefold()
    for keyword in IMAGE_TRIGGER_KEYWORDS:
        if keyword.isascii() and keyword.isalpha():
            if re.search(rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])", low):
                return True
        elif keyword in low:
            return True
    return False


def extract_attachment_url(message: discord.Message) -> str:
    for att in message.attachments or []:
        content_type = (att.content_type or "").lower()
        if content_type.startswith("image/") or re.search(
            r"\.(?:png|jpe?g|webp|gif|bmp)(?:$|\?)", att.filename or "", re.I
        ):
            return att.url
    return ""


def extract_reference_url(message: discord.Message, content: str) -> str:
    attachment_url = extract_attachment_url(message)
    if attachment_url:
        return attachment_url
    urls = extract_urls(content)
    return urls[0].rstrip(".,)>]") if urls else ""


async def download_image_bytes(url: str) -> tuple[bytes, str]:
    timeout = aiohttp.ClientTimeout(total=45, connect=15, sock_read=30)
    headers = {"User-Agent": "DiscordImageBot/1.0"}
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        async with session.get(url, allow_redirects=True) as response:
            response.raise_for_status()
            mime = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if not mime.startswith("image/"):
                raise ValueError(
                    f"Reference URL image file-ஆ return செய்யவில்லை (Content-Type: {mime or 'unknown'}). "
                    "Direct image URL அல்லது Discord image attachment பயன்படுத்துங்கள்."
                )
            data = await response.read()
            if not data:
                raise RuntimeError("Reference image bytes காலியாக உள்ளது.")
            if len(data) > 20 * 1024 * 1024:
                raise ValueError("Reference image 20 MB-ஐ விட பெரியது.")
            return data, mime


def _sync_gemini_image(prompt: str, ref_bytes: Optional[tuple[bytes, str]]) -> tuple[bytes, str]:
    if not gemini_client:
        raise RuntimeError("GEMINI_API_KEY configure செய்யப்படவில்லை.")

    contents = []
    if ref_bytes is not None:
        img_bytes, mime = ref_bytes
        contents.append(types.Part.from_bytes(data=img_bytes, mime_type=mime))
    contents.append(prompt)

    response = gemini_client.models.generate_content(
        model=GEMINI_IMAGE_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
    )

    for candidate in response.candidates or []:
        if not candidate.content:
            continue
        for part in candidate.content.parts or []:
            inline = getattr(part, "inline_data", None)
            if inline and inline.data:
                data = inline.data
                if isinstance(data, str):
                    data = base64.b64decode(data)
                return bytes(data), "output_gemini.png"
    raise RuntimeError("Gemini response-ல் image data கிடைக்கவில்லை.")


async def run_gemini_image(prompt: str, image_url: Optional[str]) -> tuple[bytes, str]:
    ref_bytes = await download_image_bytes(image_url) if image_url else None
    return await asyncio.to_thread(_sync_gemini_image, prompt, ref_bytes)


def make_loading_embed(display_name: str, provider: str, software: str, prompt: str) -> discord.Embed:
    embed = discord.Embed(
        title="🔄 Image is readying...",
        description=(
            f"**User:** {display_name}\n"
            f"**Engine:** `{provider.upper()}`\n"
            f"**Workflow:** `{software}`\n"
            f"**Prompt:** {prompt[:250]}"
        ),
        color=discord.Color.orange(),
    )
    embed.set_footer(text="Please wait... Image ready ஆனதும் இங்கே வரும்.")
    return embed


class ChatRedirectButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            label="Go to #│・ᴀɪ-ᴄʜᴀᴛ",
            style=discord.ButtonStyle.secondary,
            emoji="💬",
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            "நார்மலா பேச **#│・ᴀɪ-ᴄʜᴀᴛ** channel-க்கு போங்க. "
            "இமேஜ் வேண்டும்னா இங்கே prompt/image அனுப்புங்க.",
            ephemeral=True,
        )


class ImageBarGuideView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)
        self.add_item(ChatRedirectButton())


intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"AI Helper Bot online: {bot.user} (chat={CHAT_MODEL})")


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot or not message.guild:
        return

    mode = get_channel_mode(message.channel)
    if mode is None:
        return

    user_id = message.author.id
    display_name = message.author.display_name
    content = (message.content or "").strip()

    if mode == "usage":
        await message.reply(build_usage_report(user_id, display_name))
        return

    if mode == "image":
        used = get_user_image_usage(user_id)
        limit = DAILY_IMAGE_LIMIT_PER_USER
        reference_url = extract_reference_url(message, content)

        try:
            if not is_image_request(content, bool(reference_url)):
                welcome_msg = await build_image_bar_welcome(display_name, content)
                await message.reply(content=welcome_msg, view=ImageBarGuideView())
                return

            if used >= limit:
                await message.reply(
                    f"**{display_name}**, இன்றைக்கான image limit முடிந்துவிட்டது "
                    f"(**{used}/{limit}**)."
                )
                return

            prompt_text = content
            if reference_url:
                prompt_text = prompt_text.replace(reference_url, "").strip()
            if not prompt_text:
                prompt_text = (
                    "Edit and enhance the provided reference image while preserving "
                    "the main subject and its recognizable details."
                )

            loading_embed = make_loading_embed(
                display_name, "gemini", "Gemini Image Generation", prompt_text
            )
            loading_embed.description += f"\n**Usage Today:** `{used}/{limit}`"
            loading_message = await message.reply(embed=loading_embed)

            try:
                image_bytes, filename = await run_gemini_image(
                    prompt_text, reference_url or None
                )
                if not image_bytes:
                    raise RuntimeError("Gemini API returned an empty image.")

                image_file = discord.File(BytesIO(image_bytes), filename=filename)
                await message.channel.send(
                    content=f"🖼️ **{display_name}** (`GEMINI`)",
                    file=image_file,
                )

                new_used, limit = increment_image_usage(user_id, "gemini")
                completed_embed = discord.Embed(
                    title="✅ Image Ready!",
                    description=(
                        f"**User:** {display_name}\n"
                        "**Engine:** `GEMINI`\n"
                        f"**Usage Today:** `{new_used}/{limit}`"
                    ),
                    color=discord.Color.green(),
                )
                await loading_message.edit(embed=completed_embed)

            except Exception as exc:
                traceback.print_exc()
                error_text = str(exc)
                lowered = error_text.casefold()

                if "429" in lowered or "resource_exhausted" in lowered or "quota" in lowered:
                    friendly_error = (
                        "Gemini API quota/rate limit முடிந்துவிட்டது. "
                        "Google AI Studio-ல் billing மற்றும் rate limits சரிபார்க்கவும்."
                    )
                elif any(token in lowered for token in (
                    "api key", "permission_denied", "401", "403"
                )):
                    friendly_error = (
                        "Gemini API key அல்லது project permission பிரச்சினை. "
                        "GEMINI_API_KEY சரியா இருக்கிறதா என்று சரிபார்க்கவும்."
                    )
                else:
                    friendly_error = f"Image generation தோல்வியடைந்தது: `{error_text[:900]}`"

                failed_embed = discord.Embed(
                    title="❌ Gemini Image Generation Failed",
                    description=(
                        f"**User:** {display_name}\n"
                        "**Engine:** `GEMINI`\n"
                        f"**Reason:** {friendly_error}\n"
                        f"**Usage:** `{used}/{limit}` (not charged)"
                    ),
                    color=discord.Color.dark_red(),
                )
                await loading_message.edit(embed=failed_embed)

        except Exception:
            print("[IMG-WORKFLOW-ERR] Failed to run Gemini image workflow:")
            traceback.print_exc()
            try:
                await message.reply(
                    "❌ Gemini image workflow-ஐ தொடங்க முடியவில்லை. Bot terminal log-ஐ சரிபார்க்கவும்."
                )
            except Exception:
                traceback.print_exc()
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
            response = await asyncio.to_thread(
                gemini_client.models.generate_content,
                model=CHAT_MODEL,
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
        except Exception as exc:
            traceback.print_exc()
            reply_text = f"Error: {exc}"

    history.append({"role": "model", "text": reply_text})
    final_msg = f"**{display_name}**, {reply_text}"
    for i in range(0, len(final_msg), 1900):
        chunk = final_msg[i : i + 1900]
        await (message.reply(chunk) if i == 0 else message.channel.send(chunk))


bot.run(DISCORD_TOKEN)
