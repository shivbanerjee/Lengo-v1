import discord
from discord.ext import commands

import config

CATS = config.CATEGORIES


def cog_commands(bot, name):
    out = []
    for cog in bot.cogs.values():
        if cog.qualified_name == name or config.COG_TO_CATEGORY.get(cog.qualified_name) == name:
            out += [c for c in cog.walk_commands() if not c.hidden]
    return sorted(out, key=lambda c: c.qualified_name)


def total_commands(bot):
    return len([c for c in bot.walk_commands() if not c.hidden])


def base_embed(bot, user):
    e = discord.Embed(color=config.COLOR)
    e.set_author(name=f"{config.BOT_NAME} HelpDesk", icon_url=bot.user.display_avatar.url)
    e.set_footer(text=f"Requested by {user} | {config.BRANDING}", icon_url=user.display_avatar.url)
    e.timestamp = discord.utils.utcnow()
    return e


def home_embed(bot, user):
    e = base_embed(bot, user)
    e.description = (
        f"`{config.PREFIX}help [command/category]` - View specific command/category. "
        f"Click on the dropdown for more information.\n"
        f"Total Commands: `{total_commands(bot)}`\n\n"
        f"```<> - Required Argument | () - Optional Argument```"
    )
    cats = "\n".join(f"{em} [**{n}**]({config.SUPPORT_URL})" for n, (em, _) in CATS.items())
    e.add_field(name="📚 Categories:", value=cats, inline=False)
    e.add_field(
        name="🔗 Links:",
        value=(
            f"[Support Server]({config.SUPPORT_URL}) | [Invite Me]({config.INVITE_URL})\n"
            f"[Privacy Policy]({config.PRIVACY_URL}) | [Terms of Service]({config.TOS_URL})"
        ),
        inline=False,
    )
    return e


def commands_list_embed(bot, user):
    e = base_embed(bot, user)
    e.title = "📜 Commands List"
    for n, (em, _) in CATS.items():
        cmds = cog_commands(bot, n)
        value = ", ".join(f"`{c.qualified_name}`" for c in cmds) or "*No commands yet*"
        e.add_field(name=f"{em} {n} ({len(cmds)})", value=value[:1024], inline=False)
    return e


def category_embed(bot, user, name):
    em, desc = CATS[name]
    cmds = cog_commands(bot, name)
    e = base_embed(bot, user)
    e.title = f"{em} {name} Commands"
    if not cmds:
        e.description = "*No commands yet*"
        return e
    lines = []
    for c in cmds:
        usage = f" {c.signature}" if c.signature else ""
        lines.append(f"`{config.PREFIX}{c.qualified_name}{usage}`\n└ {c.description or c.help or 'No description'}")
    e.description = "\n".join(lines)[:4000]
    return e


class CategorySelect(discord.ui.Select):
    def __init__(self):
        opts = [discord.SelectOption(label="Main Menu", value="Home", description="Return to main help menu", emoji="🏠")]
        opts += [discord.SelectOption(label=n, value=n, description=d, emoji=em) for n, (em, d) in CATS.items()]
        super().__init__(placeholder="Choose a Category", options=opts, row=1)

    async def callback(self, interaction):
        v = self.view
        if self.values[0] == "Home":
            await v.show(interaction, home_embed(v.bot, v.author))
        else:
            await v.show(interaction, category_embed(v.bot, v.author, self.values[0]))


class HelpView(discord.ui.View):
    def __init__(self, bot, author, show_buttons=False):
        super().__init__(timeout=300)
        self.bot, self.author, self.show_buttons = bot, author, show_buttons
        self.message = None
        self._build()

    def _build(self):
        self.clear_items()
        home = discord.ui.Button(label="Home", emoji="🏠", style=discord.ButtonStyle.secondary, row=0)
        lst = discord.ui.Button(label="Commands List", emoji="📜", style=discord.ButtonStyle.secondary, row=0)
        btn = discord.ui.Button(label="Buttons Menu", emoji="🎛️", style=discord.ButtonStyle.secondary,
                                row=0, disabled=self.show_buttons)
        home.callback = self._home
        lst.callback = self._list
        btn.callback = self._buttons
        for i in (home, lst, btn):
            self.add_item(i)
        self.add_item(CategorySelect())
        if self.show_buttons:
            # Discord limit: 5 rows x 5 = 15 buttons (last category Fun dropdown se milega)
            for i, (n, (em, _)) in enumerate(list(CATS.items())[:15]):
                b = discord.ui.Button(emoji=em, style=discord.ButtonStyle.secondary, row=2 + i // 5)
                b.callback = self._make_cat_cb(n)
                self.add_item(b)

    def _make_cat_cb(self, name):
        async def cb(interaction):
            await self.show(interaction, category_embed(self.bot, self.author, name))
        return cb

    async def show(self, interaction, embed):
        await interaction.response.edit_message(embed=embed, view=self)

    async def _home(self, interaction):
        await self.show(interaction, home_embed(self.bot, self.author))

    async def _list(self, interaction):
        await self.show(interaction, commands_list_embed(self.bot, self.author))

    async def _buttons(self, interaction):
        self.show_buttons = True
        self._build()
        await self.show(interaction, home_embed(self.bot, self.author))

    async def interaction_check(self, interaction):
        if interaction.user.id != self.author.id:
            await interaction.response.send_message("Ye menu tumhare liye nahi hai. Apna `?help` chalao.", ephemeral=True)
            return False
        return True

    async def on_timeout(self):
        for i in self.children:
            i.disabled = True
        if self.message:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass


class Help(commands.Cog, name="Help"):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(name="help", description="Show the help menu", aliases=["h"])
    async def help(self, ctx, *, query: str = None):
        if query:
            for n in CATS:
                if n.lower() == query.lower():
                    return await ctx.send(embed=category_embed(self.bot, ctx.author, n))
            cmd = self.bot.get_command(query.lower())
            if cmd and not cmd.hidden:
                e = base_embed(self.bot, ctx.author)
                e.title = f"{config.PREFIX}{cmd.qualified_name}"
                e.description = cmd.description or cmd.help or "No description"
                e.add_field(name="Usage", value=f"`{config.PREFIX}{cmd.qualified_name} {cmd.signature}`", inline=False)
                if cmd.aliases:
                    e.add_field(name="Aliases", value=", ".join(f"`{a}`" for a in cmd.aliases), inline=False)
                return await ctx.send(embed=e)
            return await ctx.send(f"❌ `{query}` naam ka command ya category nahi mila.")
        view = HelpView(self.bot, ctx.author)
        view.message = await ctx.send(
            f"My help is here for you {ctx.author.display_name}!",
            embed=home_embed(self.bot, ctx.author),
            view=view,
        )


async def setup(bot):
    await bot.add_cog(Help(bot))
