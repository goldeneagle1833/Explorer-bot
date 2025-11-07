#!/usr/bin/env python3
"""
Role Manager Bot Test & Diagnostic Script
"""

import os
import sys
import sqlite3
from pathlib import Path


def check_environment():
    """Check bot environment and setup"""
    print("🔍 Role Manager Bot Diagnostic Check")
    print("=" * 50)

    # Check Python version
    python_version = (
        f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    )
    print(f"✅ Python Version: {python_version}")

    # Check if .env file exists
    if os.path.exists(".env"):
        print("✅ .env file exists")
        # Check if token is set (without revealing it)
        from dotenv import load_dotenv

        load_dotenv()
        token = os.getenv("DISCORD_TOKEN")
        if token and token != "your_bot_token_here" and len(token) > 50:
            print("✅ Discord token is configured")
        else:
            print("❌ Discord token not configured in .env")
    else:
        print("❌ .env file not found")

    # Check RoleManager cog specifically
    role_manager_path = Path("cogs/RoleManager.py")
    if role_manager_path.exists():
        print("✅ RoleManager.py exists")

        # Check if role IDs are configured
        try:
            with open(role_manager_path, "r", encoding="utf-8") as f:
                content = f.read()
                if "1435764341243904180" in content:
                    print("⚠️  Using default target role ID - update this!")
                if "1303821914782826576" in content:
                    print("⚠️  Using default admin role ID - update this!")
        except Exception as e:
            print(f"❌ Error reading RoleManager.py: {e}")
    else:
        print("❌ RoleManager.py not found!")

    # Check required packages
    print("\n📦 Checking Dependencies:")
    try:
        import discord

        print(f"✅ discord.py version: {discord.__version__}")
    except ImportError:
        print("❌ discord.py not installed")

    # SQLite3 is part of Python standard library
    print("✅ SQLite3 available (built-in)")

    try:
        from dotenv import load_dotenv

        print("✅ python-dotenv available")
    except ImportError:
        print("❌ python-dotenv not installed")

    # Check database file and structure
    print("\n🗄️  Database Check:")
    if os.path.exists("role_assignments.db"):
        print("✅ Database file exists (role_assignments.db)")
        try:
            check_database_structure()
        except Exception as e:
            print(f"❌ Database error: {e}")
    else:
        print("ℹ️  Database file will be created on first role assignment")

    print("\n" + "=" * 50)
    print("🚀 If all checks pass, try running: python main.py")
    print("\n📋 RoleManager Commands to test:")
    print("   - /status (check bot status)")
    print("   - /roleinfo [member] (admin only)")
    print("   - /rolestats (admin only)")
    print("   - /forceexpiry (admin only)")
    print("\n⚙️  Configuration needed:")
    print("   1. Update role IDs in cogs/RoleManager.py")
    print("   2. Ensure bot has 'Manage Roles' permission")
    print("   3. Create a log channel (logs/mod-logs/role-logs/bot-logs)")


def check_database_structure():
    """Check if database has correct structure"""
    try:
        with sqlite3.connect("role_assignments.db") as conn:
            cursor = conn.cursor()

            # Check if table exists
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='role_assignments'
            """)
            table_exists = cursor.fetchone()

            if table_exists:
                print("✅ role_assignments table exists")

                # Check table structure
                cursor.execute("PRAGMA table_info(role_assignments)")
                columns = cursor.fetchall()
                expected_columns = [
                    "id",
                    "guild_id",
                    "guild_name",
                    "user_id",
                    "user_name",
                    "user_display_name",
                    "role_id",
                    "role_name",
                    "assigned_at",
                    "expires_at",
                    "removed_at",
                    "removal_reason",
                    "active",
                    "created_at",
                ]

                actual_columns = [col[1] for col in columns]
                missing_columns = [
                    col for col in expected_columns if col not in actual_columns
                ]

                if not missing_columns:
                    print("✅ Database structure is correct")

                    # Check for any data
                    cursor.execute("SELECT COUNT(*) FROM role_assignments")
                    count = cursor.fetchone()[0]
                    print(f"📊 Database contains {count} role assignment records")

                else:
                    print(f"❌ Missing database columns: {missing_columns}")
            else:
                print("❌ role_assignments table does not exist")

    except Exception as e:
        print(f"❌ Database check failed: {e}")


if __name__ == "__main__":
    check_environment()
