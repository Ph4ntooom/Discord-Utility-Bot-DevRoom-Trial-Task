import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.checks import is_admin
from bot.utils.embeds import success_embed, warning_embed

logger = logging.getLogger(__name__)


class AntiSpam(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self._msg_log = defaultdict(lambda: defaultdict(list))
        self._config_cache = {}

    async def _get_config(self, guild_id):
        if guild_id in self._config_cache:
            return self._config_cache[guild_id]

        row = await self.db.fetchrow(
            "SELECT anti_spam, spam_threshold, spam_interval FROM server_config WHERE guild_id = $1",
            guild_id,
        )
        cfg = dict(row) if row else {"anti_spam": False, "spam_threshold": 5, "spam_interval": 5}
        self._config_cache[guild_id] = cfg
        return cfg

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        cfg = await self._get_config(message.guild.id)
        if not cfg["anti_spam"]:
            return

        now = datetime.now(timezone.utc)
        threshold = cfg["spam_threshold"]
        interval = cfg["spam_interval"]

        user_log = self._msg_log[message.guild.id][message.author.id]
        user_log.append(now)

        # clean up old timestamps
        cutoff = now - timedelta(seconds=interval)
        self._msg_log[message.guild.id][message.author.id] = [t for t in user_log if t >= cutoff]
        user_log = self._msg_log[message.guild.id][message.author.id]

        if len(user_log) >= threshold:
            member = message.author
            if isinstance(member, discord.Member):
                try:
                    await member.timeout(
                        timedelta(seconds=60),
                        reason="Anti-spam: message flooding detected",
                    )
                    await message.channel.send(
                        embed=warning_embed("Anti-Spam", f"**{member}** has been timed out for 60s due to spam.")
                    )
                    logger.info("ANTISPAM | Timed out %s in guild %s", member, message.guild.id)
                except discord.Forbidden:
                    logger.warning("ANTISPAM | Cannot timeout %s - missing permissions", member)

            self._msg_log[message.guild.id][message.author.id] = []

    config_group = app_commands.Group(name="config", description="Server configuration commands")

    @config_group.command(name="antispam", description="Enable or disable anti-spam and set thresholds.")
    @app_commands.describe(
        enabled="Toggle anti-spam on/off",
        threshold="Number of messages to trigger (default 5)",
        interval="Time window in seconds (default 5)",
    )
    @is_admin()
    async def config_antispam(self, interaction: discord.Interaction, enabled: bool, threshold: app_commands.Range[int, 3, 20] = 5, interval: app_commands.Range[int, 3, 30] = 5):
        await self.db.execute(
            """
            INSERT INTO server_config (guild_id, anti_spam, spam_threshold, spam_interval)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (guild_id) DO UPDATE
                SET anti_spam = $2, spam_threshold = $3, spam_interval = $4
            """,
            interaction.guild_id, enabled, threshold, interval,
        )
        self._config_cache.pop(interaction.guild_id, None)

        status = "**enabled**" if enabled else "**disabled**"
        await interaction.response.send_message(
            embed=success_embed(
                "Anti-Spam Updated",
                f"Anti-spam is now {status}.\nThreshold: **{threshold}** messages in **{interval}** seconds.",
            )
        )

    @config_group.command(name="logchannel", description="Set the moderation log channel.")
    @app_commands.describe(channel="The channel to send mod logs to")
    @is_admin()
    async def config_logchannel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        await self.db.execute(
            """
            INSERT INTO server_config (guild_id, log_channel_id)
            VALUES ($1, $2)
            ON CONFLICT (guild_id) DO UPDATE SET log_channel_id = $2
            """,
            interaction.guild_id, channel.id,
        )
        self._config_cache.pop(interaction.guild_id, None)

        await interaction.response.send_message(
            embed=success_embed("Log Channel Set", f"Mod logs will be sent to {channel.mention}.")
        )


async def setup(bot):
    await bot.add_cog(AntiSpam(bot))
