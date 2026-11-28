import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN") or os.getenv("DISCORD_TOKEN")
if TOKEN:
    os.environ["DISCORD_TOKEN"] = TOKEN  # emoji upload script isi naam se padhta hai
OWNER_IDS = {int(i) for i in os.getenv("OWNER_IDS", "").split(",") if i.strip()}
PREFIX = "?"
BOT_NAME = "Lengo"
BRANDING = "Made with love ❤️ by Shiv / Zector"
COLOR = 0x5B2A86  # purple, embed colour

# Apne links yaha daalna
SUPPORT_URL = os.getenv("SUPPORT_SERVER", "https://discord.gg/yourserver")
INVITE_URL = os.getenv("INVITE_URL", "https://discord.com/oauth2/authorize?client_id=YOUR_ID&scope=bot+applications.commands&permissions=8")
WEBSITE = os.getenv("WEBSITE", "")
STATUS_PAGE = os.getenv("STATUS_PAGE", "")
PRIVACY_URL = "https://example.com/privacy"
TOS_URL = "https://example.com/terms"

# Category name == Cog class name (bot.get_cog(name)).
# Emoji badalna ho to custom emoji daal sakte ho, jaise "<:sec:123456789>"
CATEGORIES = {
    "Security":      ("🛡️", "View Security commands"),
    "Automod":       ("⚙️", "View Automod commands"),
    "Moderation":    ("⚠️", "View Moderation commands"),
    "Logs":          ("☁️", "View Logs commands"),
    "Customrole":    ("🎭", "View Customrole commands"),
    "Utility":       ("🔧", "View Utility commands"),
    "Giveaways":     ("🎉", "View Giveaways commands"),
    "Autoresponder": ("🤖", "View Autoresponder commands"),
    "Welcomer":      ("🔥", "View Welcomer commands"),
    "Voicemaster":   ("🎙️", "View Voicemaster commands"),
    "Ticket":        ("🎫", "View Ticket commands"),
    "Sticky":        ("📌", "View Sticky commands"),
    "Selfrole":      ("📝", "View Selfrole commands"),
    "Media":         ("🖼️", "View Media commands"),
    "Autonick":      ("✏️", "View Autonick commands"),
    "Fun":           ("🐥", "View Fun commands"),
}

# Cog (class ka qualified name) -> help category.
# Ek category me kai cogs ho sakte hain. Naya cog add karo to yaha line daal do.
COG_TO_CATEGORY = {
    "AntiNukeCore": "Security", "AntiNukeModules": "Security",
    "AutoMod": "Automod",
    "Moderation": "Moderation", "Purge": "Moderation",
    "Logging": "Logs",
    "Role": "Customrole", "Autorole": "Customrole",
    "ReactionRole": "Selfrole",
    "Autoresponder": "Autoresponder", "Autoreact": "Autoresponder",
    "Giveaway": "Giveaways",
    "Welcomer": "Welcomer",
    "Ticket System": "Ticket",
    "General": "Utility", "Stats": "Utility", "Ping": "Utility", "UserInfo": "Utility",
    "ServerInfo": "Utility", "RoleInfo": "Utility", "ChannelInfo": "Utility",
    "ListCommands": "Utility", "Tracker": "Utility", "Prefix": "Utility",
    "NoPrefix": "Utility", "Premium": "Utility", "DevJsk": "Utility", "Embeds": "Utility",
}
