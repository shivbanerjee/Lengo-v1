import asyncio
import json
import pathlib
import time
BASE = pathlib.Path(__file__).resolve().parent

import discord
from discord.ext import commands

import config

intents = discord.Intents.all()


def _get_prefix(bot, message: discord.Message):
    """Guild-wise prefix (cogs/prefix.py). Default: config.PREFIX. Mention bhi chalega."""
    prefix = config.PREFIX
    if message.guild:
        try:
            from cogs.prefix import get_prefix
            prefix = get_prefix(message.guild.id)
        except Exception:
            pass
    return commands.when_mentioned_or(prefix)(bot, message)


class Lengo(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix=_get_prefix,
            intents=intents,
            help_command=None,  # apna custom help (cogs/help.py)
            case_insensitive=True,
            allowed_mentions=discord.AllowedMentions(
                everyone=False, users=False, roles=False, replied_user=False
            ),
        )
        # Ported commands in attributes ko use karte hain
        self.start_time = time.time()
        self.BOT_NAME = config.BOT_NAME
        self.DEFAULT_PREFIX = config.PREFIX
        self.WEBSITE = config.WEBSITE
        self.SUPPORT_SERVER = config.SUPPORT_URL
        self.STATUS_PAGE = config.STATUS_PAGE
        self.INVITE_URL = config.INVITE_URL
        self.OWNER_IDS = config.OWNER_IDS

    async def setup_hook(self):
        files = sorted(p.stem for p in (BASE / "cogs").glob("*.py") if not p.stem.startswith("_"))
        if "prefix" in files:  # prefix cog sabse pehle
            files.remove("prefix")
            files.insert(0, "prefix")
        for name in files:
            try:
                await self.load_extension(f"cogs.{name}")
                print(f"[+] Loaded {name}")
            except Exception as e:
                print(f"[!] Failed {name}: {e}")
        await self.tree.sync()

    async def on_ready(self):
        print(f"Logged in as {self.user} | {len([c for c in self.walk_commands()])} commands")

    # ── Ignore system + category shortcut (Nixo se) ──
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        # Ignored channel me bot kuch respond nahi karega (sirf ignore commands allowed)
        if message.guild:
            try:
                from cogs.prefix import is_ignored
                if is_ignored(message.guild.id, message.channel.id):
                    ctx = await self.get_context(message)
                    if ctx.command and ctx.command.qualified_name in ("ignore", "unignore", "ignorelist"):
                        return await self.process_commands(message)
                    return
            except ImportError:
                pass

        ctx = await self.get_context(message)

        # `?moderation` jaisa category shortcut
        if ctx.prefix and not ctx.command:
            try:
                from utils.category_help import get_category, CategoryHelpView

                raw = message.content[len(ctx.prefix):].strip()
                query = raw.lower().split()[0] if raw else ""
                if query:
                    cat_key, cat_data = get_category(query)
                    if cat_key and cat_data:
                        view = CategoryHelpView(
                            ctx=ctx, category_key=cat_key, category_data=cat_data,
                            bot_name=self.BOT_NAME, prefix=ctx.prefix,
                        )
                        return await message.channel.send(view=view)
            except Exception:
                pass

        await self.process_commands(message)

    # ── Error handler (Nixo se) ──
    async def on_command_error(self, ctx, error):
        from utils.ui import denied_container
        from utils.cmd_help import cmd_usage_view

        if isinstance(error, commands.MissingRequiredArgument):
            view = cmd_usage_view(ctx.prefix, ctx.command.name)
            if view:
                return await ctx.send(view=view)
            return await ctx.send(**denied_container(f"Missing argument: `{error.param.name}`"))
        if isinstance(error, commands.CommandNotFound):
            return
        if isinstance(error, commands.MissingPermissions):
            return await ctx.send(**denied_container("You don't have permission to use this command!"))
        if isinstance(error, commands.BotMissingPermissions):
            return await ctx.send(**denied_container("I don't have the required permissions!"))
        if isinstance(error, commands.MemberNotFound):
            return await ctx.send(**denied_container("Member not found! Please mention a valid member."))
        if isinstance(error, commands.RoleNotFound):
            return await ctx.send(**denied_container("Role not found! Please mention a valid role."))
        if isinstance(error, commands.BadArgument):
            view = cmd_usage_view(ctx.prefix, ctx.command.name)
            if view:
                return await ctx.send(view=view)
            return await ctx.send(**denied_container(f"Invalid argument: `{error}`"))
        if isinstance(error, commands.CheckFailure):
            return await ctx.send(**denied_container("You don't have permission to use this command!"))
        if isinstance(error, commands.CommandOnCooldown):
            return await ctx.send(**denied_container(f"Command on cooldown! Try again in `{error.retry_after:.1f}s`"))


async def _auto_upload_emojis():
    """Application emojis Lengo ke app pe upload karta hai (pehli baar). Fail ho to unicode fallback."""
    uploaded_path = BASE / "emojis.uploaded.json"
    try:
        uploaded = json.loads(uploaded_path.read_text(encoding="utf-8")) if uploaded_path.exists() else {}
        defs = json.loads((BASE / "emojis.json").read_text(encoding="utf-8"))
        required = {k for k in defs if not k.startswith("_") and ((BASE / "emoji_pack") / f"{k}.png").exists() or ((BASE / "emoji_pack") / f"{k}.gif").exists()}
        required |= {k for k, v in defs.items() if not k.startswith("_") and isinstance(v, str) and v.startswith("<")}
        cached = {k for k, v in uploaded.items() if isinstance(v, dict) and v.get("id")}
        if required and required.issubset(cached):
            return
    except Exception:
        pass
    try:
        from scripts.upload_application_emojis import run as _upload_run
        await _upload_run()
        from NIXO_STUDIO.emojis import E as _emgr
        _emgr.reload()
        print("[emojis] Upload complete")
    except (Exception, SystemExit) as e:
        print(f"[emojis] Upload failed ({e!r}), fallback emojis use honge. Upar [Upload] logs dekho.")


async def main():
    if not config.TOKEN:
        print("TOKEN nahi mila .env me!")
        return
    await _auto_upload_emojis()
    async with Lengo() as bot:
        await bot.start(config.TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
