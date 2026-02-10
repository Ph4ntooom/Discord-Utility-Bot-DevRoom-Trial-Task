import logging

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.embeds import success_embed, error_embed, info_embed, INFO_CLR

logger = logging.getLogger(__name__)

NUMBER_EMOJIS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]


class PollGroup(app_commands.Group):
    def __init__(self):
        super().__init__(name="poll", description="Poll commands")


class Polls(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

        self.poll_group = PollGroup()
        self.poll_group.command(name="create", description="Create a new poll")(self.poll_create)
        self.poll_group.command(name="vote", description="Vote on an active poll")(self.poll_vote)
        self.poll_group.command(name="results", description="View poll results")(self.poll_results)
        self.poll_group.command(name="end", description="End an active poll")(self.poll_end)

    async def cog_load(self):
        self.bot.tree.add_command(self.poll_group)

    async def cog_unload(self):
        self.bot.tree.remove_command(self.poll_group.name)

    async def poll_create(
        self, interaction: discord.Interaction, question: str,
        option1: str, option2: str,
        option3: str = None, option4: str = None, option5: str = None,
        option6: str = None, option7: str = None, option8: str = None,
        option9: str = None, option10: str = None,
    ):
        options = [o for o in [option1, option2, option3, option4, option5,
                               option6, option7, option8, option9, option10] if o]

        if len(options) < 2:
            return await interaction.response.send_message(
                embed=error_embed("Too Few Options", "A poll needs at least 2 options."),
                ephemeral=True,
            )

        desc_lines = [f"{NUMBER_EMOJIS[i]}  {opt}" for i, opt in enumerate(options)]
        embed = discord.Embed(
            title=f"📊 {question}",
            description="\n".join(desc_lines),
            colour=INFO_CLR,
        )
        embed.set_footer(text=f"Poll by {interaction.user} • Use /poll vote to cast your vote")

        await interaction.response.send_message(embed=embed)
        msg = await interaction.original_response()

        for i in range(len(options)):
            await msg.add_reaction(NUMBER_EMOJIS[i])

        poll_id = await self.db.fetchval(
            "INSERT INTO polls (guild_id, channel_id, message_id, author_id, question, options) "
            "VALUES ($1, $2, $3, $4, $5, $6) RETURNING id",
            interaction.guild_id, interaction.channel_id, msg.id,
            interaction.user.id, question, options,
        )
        logger.info("POLL #%d created by %s: %s", poll_id, interaction.user, question)

    async def poll_vote(self, interaction: discord.Interaction, poll_id: int, choice: int):
        poll = await self.db.fetchrow(
            "SELECT * FROM polls WHERE id = $1 AND guild_id = $2 AND active = TRUE",
            poll_id, interaction.guild_id,
        )

        if not poll:
            return await interaction.response.send_message(
                embed=error_embed("Not Found", "No active poll with that ID in this server."),
                ephemeral=True,
            )

        if choice < 1 or choice > len(poll["options"]):
            return await interaction.response.send_message(
                embed=error_embed("Invalid Choice", f"Choose between 1 and {len(poll['options'])}."),
                ephemeral=True,
            )

        try:
            await self.db.execute(
                "INSERT INTO poll_votes (poll_id, user_id, option_idx) VALUES ($1, $2, $3) "
                "ON CONFLICT (poll_id, user_id) DO UPDATE SET option_idx = $3",
                poll_id, interaction.user.id, choice - 1,
            )
        except Exception as e:
            logger.exception("Vote insert error")
            return await interaction.response.send_message(
                embed=error_embed("Error", str(e)), ephemeral=True,
            )

        await interaction.response.send_message(
            embed=success_embed("Vote Recorded", f"You voted **{poll['options'][choice - 1]}** on poll #{poll_id}."),
            ephemeral=True,
        )

    async def poll_results(self, interaction: discord.Interaction, poll_id: int):
        poll = await self.db.fetchrow(
            "SELECT * FROM polls WHERE id = $1 AND guild_id = $2",
            poll_id, interaction.guild_id,
        )

        if not poll:
            return await interaction.response.send_message(
                embed=error_embed("Not Found", "No poll with that ID in this server."),
                ephemeral=True,
            )

        votes = await self.db.fetch(
            "SELECT option_idx, COUNT(*) as cnt FROM poll_votes WHERE poll_id = $1 GROUP BY option_idx",
            poll_id,
        )
        vote_map = {row["option_idx"]: row["cnt"] for row in votes}
        total = sum(vote_map.values()) or 1

        lines = []
        for i, opt in enumerate(poll["options"]):
            cnt = vote_map.get(i, 0)
            pct = cnt / total * 100
            bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
            lines.append(f"{NUMBER_EMOJIS[i]} **{opt}**\n{bar}  {cnt} votes ({pct:.1f}%)")

        status = "🟢 Active" if poll["active"] else "🔴 Ended"
        embed = discord.Embed(
            title=f"📊 {poll['question']}",
            description="\n\n".join(lines),
            colour=INFO_CLR,
        )
        embed.set_footer(text=f"Poll #{poll_id} • {status} • Total votes: {sum(vote_map.values())}")
        await interaction.response.send_message(embed=embed)

    async def poll_end(self, interaction: discord.Interaction, poll_id: int):
        poll = await self.db.fetchrow(
            "SELECT * FROM polls WHERE id = $1 AND guild_id = $2 AND active = TRUE",
            poll_id, interaction.guild_id,
        )

        if not poll:
            return await interaction.response.send_message(
                embed=error_embed("Not Found", "No active poll with that ID in this server."),
                ephemeral=True,
            )

        # only the poll author or an admin can end it
        if poll["author_id"] != interaction.user.id and not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message(
                embed=error_embed("Permission Denied", "Only the poll author or an admin can end this poll."),
                ephemeral=True,
            )

        await self.db.execute("UPDATE polls SET active = FALSE WHERE id = $1", poll_id)
        logger.info("POLL #%d ended by %s", poll_id, interaction.user)

        await interaction.response.send_message(
            embed=success_embed("Poll Ended", f"Poll #{poll_id} has been closed. Use `/poll results {poll_id}` to see final results.")
        )


async def setup(bot):
    await bot.add_cog(Polls(bot))
