import re
import logging
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands, tasks

from bot.utils.embeds import success_embed, error_embed, info_embed

logger = logging.getLogger(__name__)

DURATION_RE = re.compile(r"(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?")


def parse_duration(text):
    match = DURATION_RE.fullmatch(text.strip())
    if not match or not any(match.groups()):
        return None

    days = int(match.group(1) or 0)
    hours = int(match.group(2) or 0)
    minutes = int(match.group(3) or 0)
    seconds = int(match.group(4) or 0)

    delta = timedelta(days=days, hours=hours, minutes=minutes, seconds=seconds)
    if delta.total_seconds() < 10:
        return None
    return delta


class Reminders(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    async def cog_load(self):
        self.reminder_loop.start()

    async def cog_unload(self):
        self.reminder_loop.cancel()

    @tasks.loop(seconds=15)
    async def reminder_loop(self):
        now = datetime.now(timezone.utc)
        rows = await self.db.fetch("SELECT * FROM reminders WHERE remind_at <= $1", now)

        for row in rows:
            channel = self.bot.get_channel(row["channel_id"])
            if channel and isinstance(channel, discord.TextChannel):
                try:
                    embed = info_embed("⏰ Reminder", row["message"])
                    embed.add_field(name="Set", value=discord.utils.format_dt(row["created_at"], "R"))
                    await channel.send(f"<@{row['user_id']}>", embed=embed)
                except discord.HTTPException:
                    logger.warning("Could not send reminder #%d", row["id"])

            await self.db.execute("DELETE FROM reminders WHERE id = $1", row["id"])

    @reminder_loop.before_loop
    async def before_reminder_loop(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="remind", description="Set a reminder (e.g. 1h30m, 2d, 45m).")
    @app_commands.describe(duration="When to remind you (e.g. 10m, 1h30m, 2d)", message="What to remind you about")
    async def remind(self, interaction: discord.Interaction, duration: str, message: str):
        delta = parse_duration(duration)
        if delta is None:
            return await interaction.response.send_message(
                embed=error_embed("Invalid Duration", "Use a format like `10s`, `5m`, `2h`, `1d`, or `1h30m`. Minimum 10 seconds."),
                ephemeral=True,
            )

        remind_at = datetime.now(timezone.utc) + delta

        rid = await self.db.fetchval(
            "INSERT INTO reminders (user_id, channel_id, guild_id, message, remind_at) "
            "VALUES ($1, $2, $3, $4, $5) RETURNING id",
            interaction.user.id, interaction.channel_id, interaction.guild_id, message, remind_at,
        )
        logger.info("REMINDER #%d set by %s for %s", rid, interaction.user, remind_at)

        await interaction.response.send_message(
            embed=success_embed(
                "Reminder Set",
                f"I'll remind you {discord.utils.format_dt(remind_at, 'R')}.\n**Message:** {message}\n**ID:** #{rid}",
            ),
            ephemeral=True,
        )

    @app_commands.command(name="reminders", description="View your pending reminders.")
    async def reminders_list(self, interaction: discord.Interaction):
        rows = await self.db.fetch(
            "SELECT id, message, remind_at FROM reminders WHERE user_id = $1 ORDER BY remind_at ASC LIMIT 10",
            interaction.user.id,
        )

        if not rows:
            return await interaction.response.send_message(
                embed=info_embed("No Reminders", "You have no pending reminders."),
                ephemeral=True,
            )

        lines = [
            f"**#{row['id']}** — {discord.utils.format_dt(row['remind_at'], 'R')}\n> {row['message']}"
            for row in rows
        ]
        embed = info_embed("Your Reminders", "\n\n".join(lines))
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="cancelreminder", description="Cancel one of your reminders by ID.")
    @app_commands.describe(reminder_id="The reminder ID to cancel")
    async def cancel_reminder(self, interaction: discord.Interaction, reminder_id: int):
        result = await self.db.execute(
            "DELETE FROM reminders WHERE id = $1 AND user_id = $2",
            reminder_id, interaction.user.id,
        )

        if result == "DELETE 0":
            return await interaction.response.send_message(
                embed=error_embed("Not Found", "No reminder with that ID belongs to you."),
                ephemeral=True,
            )

        await interaction.response.send_message(
            embed=success_embed("Reminder Cancelled", f"Reminder **#{reminder_id}** has been cancelled.")
        )


async def setup(bot):
    await bot.add_cog(Reminders(bot))
