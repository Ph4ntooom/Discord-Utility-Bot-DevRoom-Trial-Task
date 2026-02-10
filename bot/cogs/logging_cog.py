import logging
import traceback
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.embeds import INFO_CLR, ERROR_CLR

logger = logging.getLogger(__name__)


class Logging(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.bot.tree.on_error = self.on_app_command_error

    async def _get_log_channel(self, guild_id):
        row = await self.db.fetchrow(
            "SELECT log_channel_id FROM server_config WHERE guild_id = $1", guild_id,
        )
        if row and row["log_channel_id"]:
            ch = self.bot.get_channel(row["log_channel_id"])
            if isinstance(ch, discord.TextChannel):
                return ch
        return None

    async def _send_log(self, guild_id, embed):
        ch = await self._get_log_channel(guild_id)
        if ch:
            try:
                await ch.send(embed=embed)
            except discord.HTTPException:
                pass

    @commands.Cog.listener()
    async def on_app_command_completion(self, interaction: discord.Interaction, command: app_commands.Command):
        guild_id = interaction.guild_id or 0

        await self.db.execute(
            "INSERT INTO command_logs (guild_id, user_id, command) VALUES ($1, $2, $3)",
            guild_id, interaction.user.id, command.qualified_name,
        )
        logger.info("CMD | /%s by %s (guild %s)", command.qualified_name, interaction.user, guild_id)

        if guild_id:
            embed = discord.Embed(
                title="Command Used",
                description=f"**/{command.qualified_name}** by {interaction.user.mention}",
                colour=INFO_CLR,
                timestamp=datetime.now(timezone.utc),
            )
            embed.set_footer(text=f"Channel: #{interaction.channel}")
            await self._send_log(guild_id, embed)

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if hasattr(error, "handled"):
            return

        tb = "".join(traceback.format_exception(type(error), error, error.__traceback__))
        logger.error("Unhandled app command error:\n%s", tb)

        guild_id = interaction.guild_id or 0
        if guild_id:
            embed = discord.Embed(
                title="⚠️ Command Error",
                description=f"```{error}```",
                colour=ERROR_CLR,
                timestamp=datetime.now(timezone.utc),
            )
            await self._send_log(guild_id, embed)

        msg = "An unexpected error occurred. The bot maintainers have been notified."
        if interaction.response.is_done():
            await interaction.followup.send(msg, ephemeral=True)
        else:
            await interaction.response.send_message(msg, ephemeral=True)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        logger.info("JOIN | %s joined %s", member, member.guild)
        embed = discord.Embed(
            title="Member Joined",
            description=f"{member.mention} ({member})",
            colour=0x2ECC71,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Account Created", value=discord.utils.format_dt(member.created_at, "R"))
        await self._send_log(member.guild.id, embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        logger.info("LEAVE | %s left %s", member, member.guild)
        embed = discord.Embed(
            title="Member Left",
            description=f"{member.mention} ({member})",
            colour=0xE74C3C,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        await self._send_log(member.guild.id, embed)


async def setup(bot):
    await bot.add_cog(Logging(bot))
