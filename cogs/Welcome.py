from discord.ext import commands


class MinimalCog(commands.Cog):
    """Minimal cog - bot is focused on RoleManager functionality"""

    def __init__(self, bot):
        self.bot = bot

    # Simple member join logging (optional)
    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Log when new members join"""
        print(f"👋 New member joined: {member} in {member.guild.name}")


# Required function for cogs
async def setup(bot):
    await bot.add_cog(MinimalCog(bot))
