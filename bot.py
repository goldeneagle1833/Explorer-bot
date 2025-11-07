import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Bot configuration
intents = discord.Intents.default()
intents.message_content = (
    True  # Required for prefix commands - ENABLE THIS INTENT IN DEVELOPER PORTAL!
)
intents.guilds = True
intents.members = (
    True  # Required for role tracking - ENABLE THIS INTENT IN DEVELOPER PORTAL!
)

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    """Event triggered when bot is ready and online"""
    print(f"{bot.user} has connected to Discord!")
    print(f"Bot is in {len(bot.guilds)} guilds")
    print(f"Bot ID: {bot.user.id}")

    # Load extensions
    await load_extensions()

    # Sync commands globally
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} command(s)")
    except Exception as e:
        print(f"Failed to sync commands: {e}")

    print("🎉 Bot is ready to receive commands!")


@bot.event
async def on_message(message):
    """Debug message events"""
    # Ignore bot messages
    if message.author == bot.user:
        return

    # Debug: Print all messages that start with command prefix
    if message.content.startswith(bot.command_prefix):
        print(
            f"📨 Command received: {message.content} from {message.author} in {message.guild}"
        )
        print(f"🔍 Message content intent enabled: {bot.intents.message_content}")
        print(f"🔍 Command prefix: '{bot.command_prefix}'")

    # Process commands
    await bot.process_commands(message)


@bot.event
async def on_guild_join(guild):
    """Event triggered when bot joins a new guild"""
    print(f"Joined guild: {guild.name} (ID: {guild.id})")


@bot.event
async def on_guild_remove(guild):
    """Event triggered when bot leaves a guild"""
    print(f"Left guild: {guild.name} (ID: {guild.id})")


@bot.event
async def on_command_error(ctx, error):
    """Global error handler for commands"""
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("❌ Command not found!")
        print(f"Command not found: {ctx.message.content}")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing required argument: {error.param}")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command!")
    elif isinstance(error, commands.BotMissingPermissions):
        await ctx.send("❌ I don't have the required permissions!")
    else:
        print(f"Unhandled error in {ctx.command}: {error}")
        await ctx.send("❌ An error occurred while processing the command.")


# Basic status command to check if bot is working
@bot.tree.command(name="status", description="Check bot status")
async def status(interaction: discord.Interaction):
    """Check basic bot status"""
    embed = discord.Embed(title="🤖 Role Manager Bot Status", color=0x00FF00)
    embed.add_field(name="Bot Online", value="✅ Active", inline=True)
    embed.add_field(name="Latency", value=f"{round(bot.latency * 1000)}ms", inline=True)
    embed.add_field(name="Guilds", value=len(bot.guilds), inline=True)
    embed.set_footer(text="Role Manager Bot - Focused on role management functionality")
    await interaction.response.send_message(embed=embed)


# Load extensions/cogs (if you want to use them)
async def load_extensions():
    """Load all cog files from the cogs directory"""
    try:
        print("🔄 Loading extensions...")
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py") and not filename.startswith("_"):
                try:
                    await bot.load_extension(f"cogs.{filename[:-3]}")
                    print(f"✅ Loaded extension: {filename[:-3]}")
                except Exception as ext_error:
                    print(f"❌ Failed to load {filename[:-3]}: {ext_error}")
        print(f"📋 Loaded {len(bot.cogs)} cogs total")
    except FileNotFoundError:
        print("❌ No cogs directory found, skipping extension loading")
    except Exception as e:
        print(f"❌ Failed to load extensions: {e}")


if __name__ == "__main__":
    # Get token from environment variable
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        print("Error: DISCORD_TOKEN not found in environment variables!")
        print("Please create a .env file with your bot token.")
    else:
        bot.run(token)
