import discord
from discord import app_commands


def is_moderator():
    async def predicate(interaction: discord.Interaction):
        if not interaction.guild:
            raise app_commands.NoPrivateMessage()
        perms = interaction.user.guild_permissions
        if not perms.manage_messages:
            raise app_commands.MissingPermissions(["manage_messages"])
        return True

    return app_commands.check(predicate)


def is_admin():
    async def predicate(interaction: discord.Interaction):
        if not interaction.guild:
            raise app_commands.NoPrivateMessage()
        perms = interaction.user.guild_permissions
        if not perms.administrator:
            raise app_commands.MissingPermissions(["administrator"])
        return True

    return app_commands.check(predicate)
