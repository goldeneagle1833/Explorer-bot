# Discord Role Manager Bot

A Discord bot focused on role management with automatic role tracking and expiration after one year.

## Features

- 🎭 **Role Assignment Tracking**: Automatically tracks when specific roles are assigned
- ⏰ **Auto-Expiration**: Removes roles after 365 days
- 📊 **Statistics**: View role assignment stats and user information
- 🔐 **Admin Controls**: Admin-only commands for managing role data
- 📝 **Database Storage**: SQLite database for persistent role tracking
- 🔄 **Background Tasks**: Automated daily checks for expired roles

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Create Bot Application

1. Go to https://discord.com/developers/applications
2. Click "New Application" and give it a name
3. Go to the "Bot" section
4. Click "Add Bot"
5. Copy the bot token

### 3. Configure Environment

1. Copy `.env.example` to `.env`
2. Replace `your_bot_token_here` with your actual bot token
3. Optionally add your guild ID for faster development

### 4. Invite Bot to Server

Generate an invite link with the following permissions:

- Send Messages
- Use Slash Commands
- Manage Messages (for moderation commands)
- View Channels
- Read Message History

Minimum OAuth2 URL:

```
https://discord.com/api/oauth2/authorize?client_id=YOUR_BOT_ID&permissions=2048&scope=bot%20applications.commands
```

### 5. Configure Role IDs

Edit `cogs/RoleManager.py` and update these values:

```python
self.target_role_id = 1435764341243904180  # The role to track
self.admin_role_id = 1303821914782826576   # Role that can use admin commands
```

### 6. Run the Bot

```bash
python main.py
```

## Project Structure

```
ExploererDiscordBot/
├── main.py               # Entry point
├── bot.py                # Main bot file
├── cogs/                 # Command modules
│   ├── __init__.py
│   ├── RoleManager.py    # Main role management functionality
│   └── Welcome.py        # Minimal logging cog
├── role_assignments.db   # SQLite database (created automatically)
├── .env                  # Environment variables
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## Role Manager Features

### Automatic Role Tracking

- Monitors when the specified role is assigned to users
- Records assignment time and calculates expiration (1 year)
- Stores data in SQLite database for persistence

### Auto-Expiration System

- Daily background task checks for expired roles
- Automatically removes roles after 365 days
- Logs removal actions to designated log channels

### Admin Commands (Requires Admin Role)

- `/roleinfo [member]` - Check role assignment details for a user
- `/rolestats` - View comprehensive role assignment statistics

### Other Commands

- `/status` - Check bot status and connectivity

## Database Schema

The bot creates a SQLite database (`role_assignments.db`) with the following structure:

- **role_assignments** table:
  - Assignment tracking with timestamps
  - User and guild information
  - Expiration dates and removal reasons
  - Active/inactive status tracking

## Configuration

### Required Discord Permissions

- Manage Roles
- Send Messages
- Use Slash Commands
- View Channels
- Read Message History

### Environment Variables

- `DISCORD_TOKEN` - Your bot's token (required)

### Role Configuration

Update the role IDs in `RoleManager.py`:

- `target_role_id` - The role to track and auto-expire
- `admin_role_id` - Role required to use admin commands

## Log Channels

The bot automatically looks for log channels named:

- `logs`
- `mod-logs`
- `role-logs`
- `bot-logs`

Role assignments and removals will be logged to these channels if they exist.
