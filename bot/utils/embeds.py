from datetime import datetime, timezone
import discord


SUCCESS_CLR = 0x2ECC71
ERROR_CLR = 0xE74C3C
INFO_CLR = 0x3498DB
WARN_CLR = 0xF1C40F


def success_embed(title, description=""):
    return discord.Embed(
        title=f"✅ {title}",
        description=description,
        colour=SUCCESS_CLR,
        timestamp=datetime.now(timezone.utc),
    )


def error_embed(title, description=""):
    return discord.Embed(
        title=f"❌ {title}",
        description=description,
        colour=ERROR_CLR,
        timestamp=datetime.now(timezone.utc),
    )


def info_embed(title, description=""):
    return discord.Embed(
        title=f"ℹ️ {title}",
        description=description,
        colour=INFO_CLR,
        timestamp=datetime.now(timezone.utc),
    )


def warning_embed(title, description=""):
    return discord.Embed(
        title=f"⚠️ {title}",
        description=description,
        colour=WARN_CLR,
        timestamp=datetime.now(timezone.utc),
    )
