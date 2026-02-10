import logging
import sys

import discord
from discord.ext import commands

from bot.config import BotConfig, load_config
from bot.database import Database

LOG_FMT = "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s"

logger = logging.getLogger(__name__)

EXTENSIONS = [
    "bot.cogs.moderation",
    "bot.cogs.utility",
    "bot.cogs.polls",
    "bot.cogs.reminders",
    "bot.cogs.roles",
    "bot.cogs.antispam",
    "bot.cogs.logging_cog",
]


def setup_logging():
    root = logging.getLogger()
    root.setLevel(logging.INFO)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(logging.Formatter(LOG_FMT))
    root.addHandler(console)

    fh = logging.FileHandler("bot.log", encoding="utf-8")
    fh.setFormatter(logging.Formatter(LOG_FMT))
    root.addHandler(fh)


class DiscordBot(commands.Bot):
    def __init__(self, config: BotConfig):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True

        super().__init__(
            command_prefix=config.prefix,
            intents=intents,
            help_command=None,
        )

        self.config = config
        self.db = Database()

    async def setup_hook(self):
        await self.db.connect(self.config)

        for ext in EXTENSIONS:
            try:
                await self.load_extension(ext)
                logger.info("Loaded %s", ext)
            except Exception:
                logger.exception("Failed to load %s", ext)

        synced = await self.tree.sync()
        logger.info("Synced %d command(s)", len(synced))

    async def on_ready(self):
        logger.info("Logged in as %s (ID: %s)", self.user, self.user.id)
        await self.change_presence(
            activity=discord.Activity(type=discord.ActivityType.watching, name="/help")
        )

    async def close(self):
        await self.db.close()
        await super().close()


def run_bot():
    setup_logging()
    config = load_config()
    bot = DiscordBot(config)
    bot.run(config.token, log_handler=None)
