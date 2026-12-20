import os
import discord
from discord.ext import commands

TOKEN = os.getenv("DISCORD_BOT_TOKEN")

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.messages = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

PREFIX = "│・"
BANNER_URL = "https://drive.google.com/uc?export=view&id=12wXqU0ZUY-DGb9J6uKpkJIWkq87RbZQR"

ROLES_BLUEPRINT = [
    ("ꜱᴇʀᴠᴇʀ ᴀᴅᴍɪɴ", discord.Color.dark_red(), True),
    ("ᴍᴀɴᴀɢᴇᴍᴇɴᴛ", discord.Color.purple(), True),
    ("ʜᴏᴅ", discord.Color.gold(), True),
    ("ᴄʟᴀꜱꜱ ɪɴᴄʜᴀʀɢᴇ", discord.Color.blue(), True),
    ("ꜱᴛᴀꜰꜰ", discord.Color.teal(), True),
    ("ʟᴀʙ ɪɴᴄʜᴀʀɢᴇ", discord.Color.orange(), False),
    ("ᴄʀ", discord.Color.red(), True),
    ("ᴘʀᴏᴊᴇᴄᴛ & ɢʀᴏᴜᴘꜱ", discord.Color.blurple(), False),
    ("ꜱᴛᴜᴅᴇɴᴛꜱ", discord.Color.dark_theme(), False),
    ("ᴠᴇʀɪꜰɪᴇᴅ", discord.Color.green(), False),
]

SERVER_BLUEPRINT = {
    "📌 MNGPC/ECE Info": {
        "private_to": None,
        "read_only_students": True,
        "channels": [
            ("ᴀɴɴᴏᴜɴᴄᴇᴍᴇɴᴛꜱ", "text"),
            ("ᴡᴇʟᴄᴏᴍᴇʀ", "text"),
            ("ʀᴜʟᴇꜱ", "text"),
            ("ᴛɪᴍᴇᴛᴀʙʟᴇ-ᴇxᴀᴍ-ᴅᴀᴛᴇꜱ", "text"),
        ],
    },
    "🎫 Help & Tickets": {
        "private_to": None,
        "read_only_students": True,
        "channels": [
            ("ᴛɪᴄᴋᴇᴛ-ɪɴꜰᴏ", "text"),
            ("ʙᴏᴏᴋ-ᴛɪᴄᴋᴇᴛ", "text"),
        ],
    },
    "💬 Lounge": {
        "private_to": None,
        "read_only_students": False,
        "channels": [
            ("ɢᴇɴᴇʀᴀʟ-ᴄʜᴀᴛ", "text"),
            ("ᴍᴇᴍᴇꜱ-ᴄʜɪʟʟ", "text"),
            ("Study VC", "voice"),
            ("Lab Group VC", "voice"),
        ],
    },
    "🎓 Teachers": {
        "private_to": ["ꜱᴇʀᴠᴇʀ ᴀᴅᴍɪɴ", "ᴍᴀɴᴀɢᴇᴍᴇɴᴛ", "ʜᴏᴅ", "ᴄʟᴀꜱꜱ ɪɴᴄʜᴀʀɢᴇ", "ꜱᴛᴀꜰꜰ", "ᴄʀ"],
        "read_only_students": False,
        "channels": [
            ("ꜱᴛᴀꜰꜰ-ᴄʜᴀᴛ", "text"),
            ("ꜱᴛᴀꜰꜰ-ɴᴏᴛᴇꜱ", "text"),
            ("Staff VC", "voice"),
        ],
    },
    "👥 Students": {
        "private_to": None,
        "read_only_students": False,
        "channels": [
            ("ꜱᴛᴜᴅᴇɴᴛ-ᴅᴇᴛᴀɪʟꜱ", "text"),
            ("ʀᴇᴘ-ᴜᴘᴅᴀᴛᴇꜱ", "text"),
            ("ᴅᴏᴜʙᴛ-ʙᴏx", "text"),
        ],
    },
    "📚 Subjects (ECE 1st Year)": {
        "private_to": None,
        "read_only_students": False,
        "channels": [
            ("ᴛᴀᴍɪʟ", "text"),
            ("ᴄᴏᴍᴍᴜɴɪᴄᴀᴛɪᴠᴇ-ᴇɴɢʟɪꜱʜ", "text"),
            ("ʙᴇᴄᴇ", "text"),
            ("ᴘʜʏꜱɪᴄꜱ-ᴛʜᴇᴏʀʏ", "text"),
            ("ᴘʜʏꜱɪᴄꜱ-ʟᴀʙ", "text"),
            ("ᴄʜᴇᴍɪꜱᴛʀʏ-ᴛʜᴇᴏʀʏ", "text"),
            ("ᴄʜᴇᴍɪꜱᴛʀʏ-ʟᴀʙ", "text"),
            ("ᴅʀᴀꜰᴛɪɴɢ-ᴘʀᴀᴄᴛɪᴄᴇ", "text"),
            ("ᴍᴀᴛʜꜱ-ʟᴀʙ", "text"),
            ("ɴᴏᴛᴇꜱ-ᴀʀᴄʜɪᴠᴇ", "text"),
        ],
    },
    "🤖 AI Helper": {
        "private_to": None,
        "read_only_students": False,
        "channels": [
            ("ᴀɪ-ᴄʜᴀᴛ", "text"),
            ("ɪᴍᴀɢᴇ-ɢᴇɴ", "text"),
            ("ᴛᴏᴋᴇɴ-ᴜꜱᴀɢᴇ", "text"),
        ],
    },
}


def styled_name(raw: str, ch_type: str) -> str:
    if ch_type == "voice":
        return raw
    return f"{PREFIX}{raw}".lower()


def get_role_map(guild: discord.Guild) -> dict[str, discord.Role]:
    return {r.name: r for r in guild.roles}


def get_logs_channel(guild: discord.Guild) -> discord.TextChannel | None:
    target = styled_name("ꜱᴇʀᴠᴇʀ-ʟᴏɢꜱ", "text")
    return discord.utils.get(guild.text_channels, name=target)


class TicketCategorySelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Common", description="General department query", value="Common"),
            discord.SelectOption(label="Help", description="Notes, setup, or account help", value="Help"),
            discord.SelectOption(label="Problem", description="Academic or server issue", value="Problem"),
            discord.SelectOption(label="Report", description="Report misconduct or rule break", value="Report"),
            discord.SelectOption(label="Others", description="Anything else", value="Others"),
        ]
        super().__init__(
            placeholder="Select a ticket category...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="mngpc_ticket_select",
        )

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        if not guild:
            return
        category_choice = self.values[0]
        role_map = get_role_map(guild)
        ticket_cat = discord.utils.get(guild.categories, name="🎫 Help & Tickets")

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, manage_channels=True
            ),
        }
        mentions = []
        for r_name in ("ꜱᴛᴀꜰꜰ", "ᴄʀ", "ꜱᴇʀᴠᴇʀ ᴀᴅᴍɪɴ"):
            role = role_map.get(r_name)
            if role:
                overwrites[role] = discord.PermissionOverwrite(
                    view_channel=True, send_messages=True, read_message_history=True
                )
                mentions.append(role.mention)

        safe_user = "".join(c for c in interaction.user.name.lower() if c.isalnum() or c in "-_")[:20]
        ch_name = f"ticket-{category_choice.lower()}-{safe_user}"
        ticket_ch = await guild.create_text_channel(
            name=ch_name,
            category=ticket_cat,
            overwrites=overwrites,
            reason=f"Ticket opened by {interaction.user} ({category_choice})",
        )

        mention_text = " ".join(mentions)
        embed = discord.Embed(
            title=f"🎫 Ticket — {category_choice}",
            description=(
                f"Opened by {interaction.user.mention}\n"
                f"Assigned: {mention_text if mention_text else 'Staff / CR / Admin'}\n\n"
                f"Describe your issue privately here. Use **`!close`** when resolved."
            ),
            color=discord.Color.red(),
        )
        await ticket_ch.send(content=mention_text or None, embed=embed)

        logs_ch = get_logs_channel(guild)
        if logs_ch:
            await logs_ch.send(f"🎫 **Ticket Created:** `{ticket_ch.name}` ({category_choice}) by {interaction.user.mention}")

        await interaction.response.send_message(f"Ticket created: {ticket_ch.mention}", ephemeral=True)


class TicketDropdownView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketCategorySelect())


@bot.event
async def on_ready():
    bot.add_view(TicketDropdownView())
    print(f"Master Bot online: {bot.user}")


@bot.event
async def on_member_join(member: discord.Member):
    guild = member.guild
    welcome_ch = discord.utils.get(guild.text_channels, name=styled_name("ᴡᴇʟᴄᴏᴍᴇʀ", "text"))
    if welcome_ch:
        embed = discord.Embed(
            title="Welcome to MNGPC — ECE 1st Year! 🎓",
            description=(
                f"Hey {member.mention}, welcome to the official department server!\n"
                f"Here you'll get organized **announcements, subject notes, lab manuals, timetables, and updates** — all in one place.\n\n"
                f"• Read **`#│・ʀᴜʟᴇꜱ`** first\n"
                f"• Need private help? Use **`#│・ʙᴏᴏᴋ-ᴛɪᴄᴋᴇᴛ`**"
            ),
            color=discord.Color.red(),
        )
        embed.set_image(url=BANNER_URL)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Member Count", value=str(guild.member_count), inline=True)
        await welcome_ch.send(content=member.mention, embed=embed)

    logs_ch = get_logs_channel(guild)
    if logs_ch:
        await logs_ch.send(f"➕ **Member Joined:** {member.mention} (`{member.id}`)")


@bot.event
async def on_member_remove(member: discord.Member):
    logs_ch = get_logs_channel(member.guild)
    if logs_ch:
        await logs_ch.send(f"➖ **Member Left:** {member} (`{member.id}`)")


@bot.event
async def on_message_delete(message: discord.Message):
    if message.author.bot or not message.guild:
        return
    logs_ch = get_logs_channel(message.guild)
    if logs_ch and message.channel != logs_ch:
        content = (message.content or "[embed/attachment]")[:500]
        await logs_ch.send(f"🗑️ **Msg Deleted** in {message.channel.mention} by {message.author.mention}: `{content}`")


@bot.event
async def on_message_edit(before: discord.Message, after: discord.Message):
    if before.author.bot or not before.guild or before.content == after.content:
        return
    logs_ch = get_logs_channel(before.guild)
    if logs_ch and before.channel != logs_ch:
        await logs_ch.send(
            f"✏️ **Msg Edited** in {before.channel.mention} by {before.author.mention}\n"
            f"Before: `{(before.content or '')[:300]}`\nAfter: `{(after.content or '')[:300]}`"
        )


@bot.command(name="setup_ece")
@commands.has_permissions(administrator=True)
async def setup_ece(ctx: commands.Context):
    guild = ctx.guild
    await ctx.send("⚙️ Setting up MNGPC ECE server layout...")

    existing_roles = get_role_map(guild)
    for role_name, color, hoist in ROLES_BLUEPRINT:
        if role_name not in existing_roles:
            await guild.create_role(name=role_name, color=color, hoist=hoist, mentionable=True)

    role_map = get_role_map(guild)

    for cat_name, config in SERVER_BLUEPRINT.items():
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_message_history=True)
        }
        allowed_roles = config.get("private_to")
        if allowed_roles:
            overwrites[guild.default_role].view_channel = False
            for r_name in allowed_roles:
                role = role_map.get(r_name)
                if role:
                    overwrites[role] = discord.PermissionOverwrite(
                        view_channel=True, send_messages=True, read_message_history=True, connect=True
                    )

        category = discord.utils.get(guild.categories, name=cat_name)
        if not category:
            category = await guild.create_category(name=cat_name, overwrites=overwrites)
        else:
            await category.edit(overwrites=overwrites)

        for raw_name, ch_type in config["channels"]:
            ch_name = styled_name(raw_name, ch_type)
            if ch_type == "text":
                ch = discord.utils.get(category.text_channels, name=ch_name)
                if not ch:
                    ch = await guild.create_text_channel(name=ch_name, category=category)
                if config.get("read_only_students") and not allowed_roles:
                    ch_ow = {
                        guild.default_role: discord.PermissionOverwrite(
                            view_channel=True, send_messages=False, read_message_history=True
                        )
                    }
                    for r_name in ("ꜱᴇʀᴠᴇʀ ᴀᴅᴍɪɴ", "ᴍᴀɴᴀɢᴇᴍᴇɴᴛ", "ʜᴏᴅ", "ᴄʟᴀꜱꜱ ɪɴᴄʜᴀʀɢᴇ", "ꜱᴛᴀꜰꜰ", "ᴄʀ"):
                        if r_name in role_map:
                            ch_ow[role_map[r_name]] = discord.PermissionOverwrite(
                                view_channel=True, send_messages=True, read_message_history=True
                            )
                    await ch.edit(overwrites=ch_ow)
            elif ch_type == "voice":
                if not discord.utils.get(category.voice_channels, name=ch_name):
                    await guild.create_voice_channel(name=ch_name, category=category)

    # Private Logs category & channel (Server Admin only)
    logs_cat = discord.utils.get(guild.categories, name="🔒 Admin Logs")
    admin_role = role_map.get("ꜱᴇʀᴠᴇʀ ᴀᴅᴍɪɴ")
    logs_ow = {guild.default_role: discord.PermissionOverwrite(view_channel=False)}
    if admin_role:
        logs_ow[admin_role] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True
        )
    if not logs_cat:
        logs_cat = await guild.create_category(name="🔒 Admin Logs", overwrites=logs_ow)
    logs_ch_name = styled_name("ꜱᴇʀᴠᴇʀ-ʟᴏɢꜱ", "text")
    logs_ch = discord.utils.get(logs_cat.text_channels, name=logs_ch_name)
    if not logs_ch:
        logs_ch = await guild.create_text_channel(name=logs_ch_name, category=logs_cat, overwrites=logs_ow)

    # Auto-post Ticket Info & Dropdown Panel
    ticket_info_ch = discord.utils.get(guild.text_channels, name=styled_name("ᴛɪᴄᴋᴇᴛ-ɪɴꜰᴏ", "text"))
    if ticket_info_ch:
        info_embed = discord.Embed(
            title="How to Book a Ticket 🎫",
            description=(
                "1. Go to **`#│・ʙᴏᴏᴋ-ᴛɪᴄᴋᴇᴛ`**.\n"
                "2. Click the dropdown arrow and select your category (**Common**, **Help**, **Problem**, **Report**, or **Others**).\n"
                "3. A private ticket opens automatically and notifies **Staff**, **CR**, and **Server Admin**."
            ),
            color=discord.Color.dark_red(),
        )
        await ticket_info_ch.send(embed=info_embed)

    book_ticket_ch = discord.utils.get(guild.text_channels, name=styled_name("ʙᴏᴏᴋ-ᴛɪᴄᴋᴇᴛ", "text"))
    if book_ticket_ch:
        panel_embed = discord.Embed(
            title="Private Support & Ticket Booking",
            description=(
                "Need private help from Staff, CR, or Server Admin, or want to convey something confidential?\n"
                "Select a category from the dropdown below to open a ticket."
            ),
            color=discord.Color.red(),
        )
        await book_ticket_ch.send(embed=panel_embed, view=TicketDropdownView())

    if logs_ch:
        await logs_ch.send(f"🛠️ **Setup Completed** by {ctx.author.mention}")
    await ctx.send("✅ MNGPC ECE Master Server setup complete (including `🤖 AI Helper` & `🔒 Admin Logs`).")


@bot.command(name="close")
async def close_ticket(ctx: commands.Context):
    if not ctx.channel.name.startswith("ticket-"):
        await ctx.reply("This command only works inside a ticket channel.")
        return
    logs_ch = get_logs_channel(ctx.guild)
    if logs_ch:
        await logs_ch.send(f"🔒 **Ticket Closed:** `{ctx.channel.name}` by {ctx.author.mention}")
    await ctx.send("Closing ticket...")
    await ctx.channel.delete(reason=f"Closed by {ctx.author}")


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("Set DISCORD_BOT_TOKEN environment variable.")
    bot.run(TOKEN)
