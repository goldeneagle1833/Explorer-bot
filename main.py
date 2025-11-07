#!/usr/bin/env python3
"""
Discord Bot Main Entry Point
Run this file to start the bot.
"""

import os
import sys


def main():
    """Main function to run the bot"""
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required!")
        sys.exit(1)

    # Create .env file if it doesn't exist
    if not os.path.exists(".env"):
        print("📝 Creating .env file template...")
        with open(".env", "w") as f:
            f.write("# Discord Bot Token\n")
            f.write("DISCORD_TOKEN=your_bot_token_here\n")
        print("✅ Created .env file. Please add your bot token!")
        return

    # Import and run bot
    try:
        print("🚀 Starting Discord bot...")
        from bot import bot

        # Get token from environment variable
        token = os.getenv("DISCORD_TOKEN")
        if not token:
            print("❌ Error: DISCORD_TOKEN not found in environment variables!")
            print("Please add your bot token to the .env file:")
            print("DISCORD_TOKEN=your_bot_token_here")
            return

        # Run the bot
        bot.run(token)

    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
    except Exception as e:
        print(f"❌ Error starting bot: {e}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
