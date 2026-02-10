import logging

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.embeds import info_embed, INFO_CLR

logger = logging.getLogger(__name__)


class Utility(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show all available commands.")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📖 Bot Command Reference",
            description="All available slash commands grouped by category.",
            colour=INFO_CLR,
        )

        embed.add_field(
            name="🔨 Moderation",
            value=(
                "`/kick` - Kick a member\n"
                "`/ban` - Ban a member\n"
                "`/unban` - Unban a user by ID\n"
                "`/warn` - Warn a member\n"
                "`/warnings` - View member warnings\n"
                "`/clearwarnings` - Clear member warnings\n"
                "`/purge` - Bulk-delete messages"
            ),
            inline=False,
        )

        embed.add_field(
            name="🔧 Utility",
            value=(
                "`/help` - This help menu\n"
                "`/serverinfo` - Server information\n"
                "`/userinfo` - User information\n"
                "`/avatar` - Show a user's avatar\n"
                "`/ping` - Bot latency"
            ),
            inline=False,
        )

        embed.add_field(
            name="📊 Polls",
            value=(
                "`/poll create` - Create a new poll\n"
                "`/poll vote` - Vote on an active poll\n"
                "`/poll results` - View poll results\n"
                "`/poll end` - End a poll"
            ),
            inline=False,
        )

        embed.add_field(
            name="⏰ Reminders",
            value=(
                "`/remind` - Set a reminder\n"
                "`/reminders` - View your reminders\n"
                "`/cancelreminder` - Cancel a reminder"
            ),
            inline=False,
        )

        embed.add_field(
            name="🎭 Roles",
            value=(
                "`/role add` - Add a role to a member\n"
                "`/role remove` - Remove a role from a member\n"
                "`/role info` - Info about a role"
            ),
            inline=False,
        )

        embed.add_field(
            name="⚙️ Configuration",
            value=(
                "`/config logchannel` - Set the log channel\n"
                "`/config antispam` - Toggle anti-spam"
            ),
            inline=False,
        )

        embed.set_footer(text="Use each command for more details.")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="serverinfo", description="Show information about the server.")
    async def serverinfo(self, interaction: discord.Interaction):
        guild = interaction.guild
        if not guild:
            return await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)

        embed = discord.Embed(title=guild.name, colour=INFO_CLR)
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        embed.add_field(name="Owner", value=str(guild.owner), inline=True)
        embed.add_field(name="Members", value=str(guild.member_count), inline=True)
        embed.add_field(name="Roles", value=str(len(guild.roles)), inline=True)
        embed.add_field(name="Text Channels", value=str(len(guild.text_channels)), inline=True)
        embed.add_field(name="Voice Channels", value=str(len(guild.voice_channels)), inline=True)
        embed.add_field(name="Boost Level", value=str(guild.premium_tier), inline=True)
        embed.add_field(name="Boosts", value=str(guild.premium_subscription_count), inline=True)
        embed.add_field(name="Created", value=discord.utils.format_dt(guild.created_at, "R"), inline=True)
        embed.add_field(name="Server ID", value=str(guild.id), inline=True)

        if guild.banner:
            embed.set_image(url=guild.banner.url)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="userinfo", description="Show information about a user.")
    @app_commands.describe(member="The user to look up (defaults to yourself)")
    async def userinfo(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        if not isinstance(member, discord.Member):
            return await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)

        roles = [r.mention for r in reversed(member.roles) if r != interaction.guild.default_role]

        embed = discord.Embed(title=str(member), colour=member.colour)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="ID", value=str(member.id), inline=True)
        embed.add_field(name="Nickname", value=member.nick or "None", inline=True)
        embed.add_field(name="Bot", value="Yes" if member.bot else "No", inline=True)
        embed.add_field(
            name="Joined Server",
            value=discord.utils.format_dt(member.joined_at, "R") if member.joined_at else "Unknown",
            inline=True,
        )
        embed.add_field(name="Account Created", value=discord.utils.format_dt(member.created_at, "R"), inline=True)
        embed.add_field(
            name=f"Roles ({len(roles)})",
            value=", ".join(roles[:20]) if roles else "None",
            inline=False,
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="avatar", description="Show a user's avatar.")
    @app_commands.describe(member="The user whose avatar to show")
    async def avatar(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        embed = discord.Embed(title=f"{member}'s Avatar", colour=INFO_CLR)
        embed.set_image(url=member.display_avatar.with_size(1024).url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="ping", description="Check the bot's latency.")
    async def ping(self, interaction: discord.Interaction):
        latency_ms = round(self.bot.latency * 1000)
        await interaction.response.send_message(
            embed=info_embed("Pong!", f"Latency: **{latency_ms}ms**")
        )


async def setup(bot):
    await bot.add_cog(Utility(bot))
