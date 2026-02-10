import logging

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.checks import is_moderator
from bot.utils.embeds import error_embed, success_embed, info_embed

logger = logging.getLogger(__name__)


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    async def _log_action(self, guild_id, action, target_id, moderator_id, reason):
        await self.db.execute(
            "INSERT INTO mod_actions (guild_id, action, target_id, moderator_id, reason) "
            "VALUES ($1, $2, $3, $4, $5)",
            guild_id, action, target_id, moderator_id, reason,
        )

    @app_commands.command(name="kick", description="Kick a member from the server.")
    @app_commands.describe(member="Member to kick", reason="Reason for the kick")
    @app_commands.default_permissions(kick_members=True)
    @is_moderator()
    async def kick(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        if member.top_role >= interaction.user.top_role:
            return await interaction.response.send_message(
                embed=error_embed("Cannot Kick", "That member has an equal or higher role than you."),
                ephemeral=True,
            )

        if member.id == interaction.guild.owner_id:
            return await interaction.response.send_message(
                embed=error_embed("Cannot Kick", "You cannot kick the server owner."),
                ephemeral=True,
            )

        try:
            await member.kick(reason=reason)
        except discord.Forbidden:
            return await interaction.response.send_message(
                embed=error_embed("Permission Denied", "I don't have permission to kick that member."),
                ephemeral=True,
            )

        await self._log_action(interaction.guild_id, "kick", member.id, interaction.user.id, reason)
        logger.info("KICK | %s kicked %s | Reason: %s", interaction.user, member, reason)

        await interaction.response.send_message(
            embed=success_embed("Member Kicked", f"**{member}** was kicked.\n**Reason:** {reason}")
        )

    @app_commands.command(name="ban", description="Ban a member from the server.")
    @app_commands.describe(member="Member to ban", reason="Reason for the ban", delete_days="Days of messages to delete (0-7)")
    @app_commands.default_permissions(ban_members=True)
    @is_moderator()
    async def ban(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided", delete_days: app_commands.Range[int, 0, 7] = 0):
        if member.top_role >= interaction.user.top_role:
            return await interaction.response.send_message(
                embed=error_embed("Cannot Ban", "That member has an equal or higher role than you."),
                ephemeral=True,
            )

        if member.id == interaction.guild.owner_id:
            return await interaction.response.send_message(
                embed=error_embed("Cannot Ban", "You cannot ban the server owner."),
                ephemeral=True,
            )

        try:
            await member.ban(reason=reason, delete_message_days=delete_days)
        except discord.Forbidden:
            return await interaction.response.send_message(
                embed=error_embed("Permission Denied", "I don't have permission to ban that member."),
                ephemeral=True,
            )

        await self._log_action(interaction.guild_id, "ban", member.id, interaction.user.id, reason)
        logger.info("BAN | %s banned %s | Reason: %s", interaction.user, member, reason)

        await interaction.response.send_message(
            embed=success_embed("Member Banned", f"**{member}** was banned.\n**Reason:** {reason}")
        )

    @app_commands.command(name="unban", description="Unban a user by their ID.")
    @app_commands.describe(user_id="The ID of the user to unban", reason="Reason for the unban")
    @app_commands.default_permissions(ban_members=True)
    @is_moderator()
    async def unban(self, interaction: discord.Interaction, user_id: str, reason: str = "No reason provided"):
        try:
            uid = int(user_id)
        except ValueError:
            return await interaction.response.send_message(
                embed=error_embed("Invalid ID", "Please provide a valid user ID."),
                ephemeral=True,
            )

        try:
            user = await self.bot.fetch_user(uid)
            await interaction.guild.unban(user, reason=reason)
        except discord.NotFound:
            return await interaction.response.send_message(
                embed=error_embed("Not Found", "That user is not banned or does not exist."),
                ephemeral=True,
            )
        except discord.Forbidden:
            return await interaction.response.send_message(
                embed=error_embed("Permission Denied", "I don't have permission to unban that user."),
                ephemeral=True,
            )

        await self._log_action(interaction.guild_id, "unban", uid, interaction.user.id, reason)
        logger.info("UNBAN | %s unbanned %s | Reason: %s", interaction.user, user, reason)

        await interaction.response.send_message(
            embed=success_embed("User Unbanned", f"**{user}** was unbanned.\n**Reason:** {reason}")
        )

    @app_commands.command(name="warn", description="Issue a warning to a member.")
    @app_commands.describe(member="Member to warn", reason="Reason for the warning")
    @app_commands.default_permissions(manage_messages=True)
    @is_moderator()
    async def warn(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        await self.db.execute(
            "INSERT INTO warnings (guild_id, user_id, moderator_id, reason) VALUES ($1, $2, $3, $4)",
            interaction.guild_id, member.id, interaction.user.id, reason,
        )

        count = await self.db.fetchval(
            "SELECT COUNT(*) FROM warnings WHERE guild_id = $1 AND user_id = $2",
            interaction.guild_id, member.id,
        )

        await self._log_action(interaction.guild_id, "warn", member.id, interaction.user.id, reason)
        logger.info("WARN | %s warned %s | Reason: %s", interaction.user, member, reason)

        await interaction.response.send_message(
            embed=success_embed(
                "Warning Issued",
                f"**{member}** has been warned.\n**Reason:** {reason}\n**Total warnings:** {count}",
            )
        )

    @app_commands.command(name="warnings", description="View warnings for a member.")
    @app_commands.describe(member="Member to check")
    @is_moderator()
    async def warnings(self, interaction: discord.Interaction, member: discord.Member):
        rows = await self.db.fetch(
            "SELECT id, moderator_id, reason, created_at FROM warnings "
            "WHERE guild_id = $1 AND user_id = $2 ORDER BY created_at DESC LIMIT 10",
            interaction.guild_id, member.id,
        )

        if not rows:
            return await interaction.response.send_message(
                embed=info_embed("No Warnings", f"**{member}** has no warnings."),
                ephemeral=True,
            )

        lines = []
        for row in rows:
            ts = discord.utils.format_dt(row["created_at"], "R")
            lines.append(f"**#{row['id']}** by <@{row['moderator_id']}> {ts}\n> {row['reason']}")

        embed = info_embed(f"Warnings for {member}", "\n\n".join(lines))
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="clearwarnings", description="Clear all warnings for a member.")
    @app_commands.describe(member="Member whose warnings to clear")
    @app_commands.default_permissions(administrator=True)
    @is_moderator()
    async def clearwarnings(self, interaction: discord.Interaction, member: discord.Member):
        result = await self.db.execute(
            "DELETE FROM warnings WHERE guild_id = $1 AND user_id = $2",
            interaction.guild_id, member.id,
        )
        count = int(result.split()[-1])

        await interaction.response.send_message(
            embed=success_embed("Warnings Cleared", f"Removed **{count}** warning(s) from **{member}**.")
        )

    @app_commands.command(name="purge", description="Delete a number of messages from the current channel.")
    @app_commands.describe(amount="Number of messages to delete (1-100)", reason="Reason for purge")
    @app_commands.default_permissions(manage_messages=True)
    @is_moderator()
    async def purge(self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 100], reason: str = "No reason provided"):
        await interaction.response.defer(ephemeral=True)

        try:
            deleted = await interaction.channel.purge(limit=amount, reason=reason)
        except discord.Forbidden:
            return await interaction.followup.send(
                embed=error_embed("Permission Denied", "I don't have permission to delete messages here."),
                ephemeral=True,
            )
        except discord.HTTPException as e:
            return await interaction.followup.send(
                embed=error_embed("Error", f"Failed to delete messages: {e}"),
                ephemeral=True,
            )

        await self._log_action(
            interaction.guild_id, "purge", interaction.user.id,
            interaction.user.id, f"Deleted {len(deleted)} messages - {reason}",
        )
        logger.info("PURGE | %s purged %d messages in #%s", interaction.user, len(deleted), interaction.channel)

        await interaction.followup.send(
            embed=success_embed("Messages Purged", f"Deleted **{len(deleted)}** message(s)."),
            ephemeral=True,
        )

    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message(
                embed=error_embed("Missing Permissions", f"You need: `{'`, `'.join(error.missing_permissions)}`"),
                ephemeral=True,
            )
        elif isinstance(error, app_commands.NoPrivateMessage):
            await interaction.response.send_message(
                embed=error_embed("Server Only", "This command can only be used in a server."),
                ephemeral=True,
            )
        else:
            logger.exception("Unhandled error in Moderation cog", exc_info=error)
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    embed=error_embed("Error", "An unexpected error occurred."),
                    ephemeral=True,
                )


async def setup(bot):
    await bot.add_cog(Moderation(bot))
