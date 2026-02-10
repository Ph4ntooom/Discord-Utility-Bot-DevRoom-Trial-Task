import logging

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.checks import is_moderator
from bot.utils.embeds import success_embed, error_embed

logger = logging.getLogger(__name__)


class RoleGroup(app_commands.Group):
    def __init__(self):
        super().__init__(name="role", description="Role management commands")


class Roles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

        self.role_group = RoleGroup()
        self.role_group.command(name="add", description="Add a role to a member")(self.role_add)
        self.role_group.command(name="remove", description="Remove a role from a member")(self.role_remove)
        self.role_group.command(name="info", description="Show information about a role")(self.role_info)

    async def cog_load(self):
        self.bot.tree.add_command(self.role_group)

    async def cog_unload(self):
        self.bot.tree.remove_command(self.role_group.name)

    @is_moderator()
    async def role_add(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        if role >= interaction.user.top_role:
            return await interaction.response.send_message(
                embed=error_embed("Hierarchy Error", "You can't assign a role equal to or higher than your own."),
                ephemeral=True,
            )

        if role in member.roles:
            return await interaction.response.send_message(
                embed=error_embed("Already Has Role", f"**{member}** already has {role.mention}."),
                ephemeral=True,
            )

        try:
            await member.add_roles(role, reason=f"Added by {interaction.user}")
        except discord.Forbidden:
            return await interaction.response.send_message(
                embed=error_embed("Permission Denied", "I can't assign that role."),
                ephemeral=True,
            )

        logger.info("ROLE ADD | %s gave %s to %s", interaction.user, role, member)
        await interaction.response.send_message(
            embed=success_embed("Role Added", f"Added {role.mention} to **{member}**.")
        )

    @is_moderator()
    async def role_remove(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        if role >= interaction.user.top_role:
            return await interaction.response.send_message(
                embed=error_embed("Hierarchy Error", "You can't remove a role equal to or higher than your own."),
                ephemeral=True,
            )

        if role not in member.roles:
            return await interaction.response.send_message(
                embed=error_embed("Role Not Found", f"**{member}** doesn't have {role.mention}."),
                ephemeral=True,
            )

        try:
            await member.remove_roles(role, reason=f"Removed by {interaction.user}")
        except discord.Forbidden:
            return await interaction.response.send_message(
                embed=error_embed("Permission Denied", "I can't remove that role."),
                ephemeral=True,
            )

        logger.info("ROLE REMOVE | %s removed %s from %s", interaction.user, role, member)
        await interaction.response.send_message(
            embed=success_embed("Role Removed", f"Removed {role.mention} from **{member}**.")
        )

    async def role_info(self, interaction: discord.Interaction, role: discord.Role):
        embed = discord.Embed(title=f"Role: {role.name}", colour=role.colour)
        embed.add_field(name="ID", value=str(role.id), inline=True)
        embed.add_field(name="Colour", value=str(role.colour), inline=True)
        embed.add_field(name="Position", value=str(role.position), inline=True)
        embed.add_field(name="Mentionable", value="Yes" if role.mentionable else "No", inline=True)
        embed.add_field(name="Hoisted", value="Yes" if role.hoist else "No", inline=True)
        embed.add_field(name="Members", value=str(len(role.members)), inline=True)
        embed.add_field(name="Created", value=discord.utils.format_dt(role.created_at, "R"), inline=True)

        key_perms = [
            p.replace("_", " ").title()
            for p, v in role.permissions
            if v and p in {
                "administrator", "manage_guild", "manage_roles", "manage_channels",
                "kick_members", "ban_members", "manage_messages", "mention_everyone",
            }
        ]
        embed.add_field(
            name="Key Permissions",
            value=", ".join(key_perms) if key_perms else "None",
            inline=False,
        )

        await interaction.response.send_message(embed=embed)


async def setup(bot):
    await bot.add_cog(Roles(bot))
