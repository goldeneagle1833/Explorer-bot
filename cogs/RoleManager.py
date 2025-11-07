import discord
from discord.ext import commands, tasks
from discord import app_commands
import sqlite3
from datetime import datetime, timedelta


class RoleManager(commands.Cog):
    """Role management system for tracking and auto-removing roles after a year"""

    def __init__(self, bot):
        self.bot = bot
        self.target_role_id = 1435764341243904180
        self.admin_role_id = 1303821914782826576  # Admin role ID
        self.db_file = "role_assignments.db"

        # Initialize database
        self.init_database()

        # Start the background task to check for expired roles
        self.check_expired_roles.start()

    def has_admin_role(self, member: discord.Member) -> bool:
        """Check if member has the admin role"""
        return any(role.id == self.admin_role_id for role in member.roles)

    def cog_unload(self):
        """Clean up when cog is unloaded"""
        self.check_expired_roles.cancel()

    def init_database(self):
        """Initialize SQLite database and create tables"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS role_assignments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        guild_id TEXT NOT NULL,
                        guild_name TEXT NOT NULL,
                        user_id TEXT NOT NULL,
                        user_name TEXT NOT NULL,
                        user_display_name TEXT NOT NULL,
                        role_id TEXT NOT NULL,
                        role_name TEXT NOT NULL,
                        assigned_at TIMESTAMP NOT NULL,
                        expires_at TIMESTAMP NOT NULL,
                        removed_at TIMESTAMP NULL,
                        removal_reason TEXT NULL,
                        active BOOLEAN NOT NULL DEFAULT 1,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Create index for faster queries
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_user_guild 
                    ON role_assignments(user_id, guild_id, active)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_expires_at 
                    ON role_assignments(expires_at, active)
                """)

                conn.commit()
                print("✅ Database initialized successfully")
        except Exception as e:
            print(f"❌ Error initializing database: {e}")

    def add_role_assignment(self, guild, member, role):
        """Add a new role assignment to the database"""
        try:
            assigned_at = datetime.now()
            expires_at = assigned_at + timedelta(days=365)

            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO role_assignments (
                        guild_id, guild_name, user_id, user_name, user_display_name,
                        role_id, role_name, assigned_at, expires_at, active
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        str(guild.id),
                        guild.name,
                        str(member.id),
                        str(member),
                        member.display_name,
                        str(role.id),
                        role.name,
                        assigned_at,
                        expires_at,
                        True,
                    ),
                )
                conn.commit()
                return assigned_at, expires_at
        except Exception as e:
            print(f"❌ Error adding role assignment: {e}")
            return None, None

    def remove_role_assignment(self, user_id, guild_id, reason="manual"):
        """Mark role assignment as removed in the database"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    UPDATE role_assignments 
                    SET active = 0, removed_at = ?, removal_reason = ?
                    WHERE user_id = ? AND guild_id = ? AND active = 1
                """,
                    (datetime.now(), reason, str(user_id), str(guild_id)),
                )
                conn.commit()
        except Exception as e:
            print(f"❌ Error removing role assignment: {e}")

    def get_user_role_info(self, user_id, guild_id):
        """Get role assignment info for a specific user"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT * FROM role_assignments 
                    WHERE user_id = ? AND guild_id = ?
                    ORDER BY assigned_at DESC LIMIT 1
                """,
                    (str(user_id), str(guild_id)),
                )
                return cursor.fetchone()
        except Exception as e:
            print(f"❌ Error getting user role info: {e}")
            return None

    def get_expired_assignments(self):
        """Get all expired role assignments that are still active"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT guild_id, user_id, role_id, user_name, guild_name, role_name, assigned_at
                    FROM role_assignments 
                    WHERE active = 1 AND expires_at <= ?
                """,
                    (datetime.now(),),
                )
                return cursor.fetchall()
        except Exception as e:
            print(f"❌ Error getting expired assignments: {e}")
            return []

    def get_guild_stats(self, guild_id):
        """Get statistics for a specific guild"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()

                # Total assignments
                cursor.execute(
                    """
                    SELECT COUNT(*) FROM role_assignments WHERE guild_id = ?
                """,
                    (str(guild_id),),
                )
                total = cursor.fetchone()[0]

                # Active assignments
                cursor.execute(
                    """
                    SELECT COUNT(*) FROM role_assignments WHERE guild_id = ? AND active = 1
                """,
                    (str(guild_id),),
                )
                active = cursor.fetchone()[0]

                return total, active
        except Exception as e:
            print(f"❌ Error getting guild stats: {e}")
            return 0, 0

    def get_guild_users(self, guild_id):
        """Get detailed user information for a specific guild"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()

                # Get active users
                cursor.execute(
                    """
                    SELECT user_display_name, assigned_at, expires_at 
                    FROM role_assignments 
                    WHERE guild_id = ? AND active = 1
                    ORDER BY assigned_at DESC
                """,
                    (str(guild_id),),
                )
                active_users = cursor.fetchall()

                # Get inactive users (recently removed)
                cursor.execute(
                    """
                    SELECT user_display_name, assigned_at, removed_at, removal_reason 
                    FROM role_assignments 
                    WHERE guild_id = ? AND active = 0
                    ORDER BY removed_at DESC LIMIT 5
                """,
                    (str(guild_id),),
                )
                inactive_users = cursor.fetchall()

                return active_users, inactive_users
        except Exception as e:
            print(f"❌ Error getting guild users: {e}")
            return [], []

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        """Listen for role changes and track the target role"""
        before_roles = set(role.id for role in before.roles)
        after_roles = set(role.id for role in after.roles)

        # Check if the target role was added
        if (
            self.target_role_id not in before_roles
            and self.target_role_id in after_roles
        ):
            await self.role_assigned(after)

        # Check if the target role was removed (manual removal)
        elif (
            self.target_role_id in before_roles
            and self.target_role_id not in after_roles
        ):
            await self.role_removed(after)

    async def role_assigned(self, member):
        """Handle when the target role is assigned to a member"""
        try:
            # Get the role object
            role = member.guild.get_role(self.target_role_id)
            if not role:
                print(
                    f"Role {self.target_role_id} not found in guild {member.guild.name}"
                )
                return

            # Record the assignment in database
            assignment_time, expiry_time = self.add_role_assignment(
                member.guild, member, role
            )

            if assignment_time and expiry_time:
                print(
                    f"✅ Tracked role assignment: {role.name} -> {member} in {member.guild.name}"
                )
                print(f"📅 Role will expire on: {expiry_time}")

                # Optionally send a log message to a specific channel
                await self.log_role_assignment(
                    member, role, assignment_time, expiry_time
                )
            else:
                print(f"❌ Failed to track role assignment for {member}")

        except Exception as e:
            print(f"Error handling role assignment: {e}")

    async def role_removed(self, member):
        """Handle when the target role is removed from a member"""
        try:
            # Mark as inactive in database
            self.remove_role_assignment(member.id, member.guild.id, "manual")
            print(f"📝 Tracked role removal: {member} in {member.guild.name}")

        except Exception as e:
            print(f"Error handling role removal: {e}")

    async def log_role_assignment(self, member, role, assigned_time, expiry_time):
        """Log role assignment to a channel (optional)"""
        try:
            # Look for a log channel (you can customize this)
            log_channel = None
            for channel in member.guild.channels:
                if channel.name.lower() in [
                    "logs",
                    "mod-logs",
                    "role-logs",
                    "bot-logs",
                ]:
                    log_channel = channel
                    break

            if log_channel and isinstance(log_channel, discord.TextChannel):
                embed = discord.Embed(
                    title="🎭 Role Assignment Tracked",
                    color=0x00FF00,
                    timestamp=datetime.now(),
                )
                embed.add_field(
                    name="User", value=f"{member.mention} ({member})", inline=False
                )
                embed.add_field(name="Role", value=f"{role.mention}", inline=True)
                embed.add_field(
                    name="Assigned At",
                    value=f"<t:{int(assigned_time.timestamp())}:F>",
                    inline=True,
                )
                embed.add_field(
                    name="Expires At",
                    value=f"<t:{int(expiry_time.timestamp())}:F>",
                    inline=True,
                )
                embed.set_footer(text=f"User ID: {member.id}")

                await log_channel.send(embed=embed)

        except Exception as e:
            print(f"Error logging role assignment: {e}")

    @tasks.loop(hours=24)  # Check every 24 hours
    async def check_expired_roles(self):
        """Background task to check and remove expired roles"""
        try:
            expired_assignments = self.get_expired_assignments()
            expired_users = []

            for assignment in expired_assignments:
                (
                    guild_id,
                    user_id,
                    role_id,
                    user_name,
                    guild_name,
                    role_name,
                    assigned_at,
                ) = assignment

                guild = self.bot.get_guild(int(guild_id))
                if not guild:
                    continue

                role = guild.get_role(int(role_id))
                if not role:
                    continue

                member = guild.get_member(int(user_id))
                if member and role in member.roles:
                    try:
                        await member.remove_roles(
                            role, reason="Role expired after 1 year"
                        )

                        # Update database
                        self.remove_role_assignment(user_id, guild_id, "expired")

                        expired_users.append(
                            (
                                guild,
                                member,
                                role,
                                {"user_name": user_name, "assigned_at": assigned_at},
                            )
                        )

                        print(
                            f"🕒 Removed expired role {role.name} from {member} in {guild.name}"
                        )

                    except Exception as e:
                        print(f"Error removing role from {user_name}: {e}")

            if expired_users:
                await self.log_expired_roles(expired_users)

        except Exception as e:
            print(f"Error in expired roles check: {e}")

    @check_expired_roles.before_loop
    async def before_check_expired_roles(self):
        """Wait for bot to be ready before starting the task"""
        await self.bot.wait_until_ready()

    async def log_expired_roles(self, expired_users):
        """Log expired role removals"""
        try:
            for guild, member, role, data in expired_users:
                # Look for a log channel
                log_channel = None
                for channel in guild.channels:
                    if channel.name.lower() in [
                        "logs",
                        "mod-logs",
                        "role-logs",
                        "bot-logs",
                    ]:
                        log_channel = channel
                        break

                if log_channel and isinstance(log_channel, discord.TextChannel):
                    embed = discord.Embed(
                        title="⏰ Role Automatically Removed",
                        color=0xFF9900,
                        timestamp=datetime.now(),
                    )
                    embed.add_field(
                        name="User", value=f"{member.mention} ({member})", inline=False
                    )
                    embed.add_field(name="Role", value=f"{role.mention}", inline=True)
                    embed.add_field(
                        name="Originally Assigned",
                        value=f"<t:{int(datetime.fromisoformat(str(data['assigned_at'])).timestamp())}:F>",
                        inline=True,
                    )
                    embed.add_field(
                        name="Reason", value="Role expired after 1 year", inline=True
                    )
                    embed.set_footer(text=f"User ID: {member.id}")

                    await log_channel.send(embed=embed)

        except Exception as e:
            print(f"Error logging expired roles: {e}")

    # Admin commands for managing the system
    @discord.app_commands.command(
        name="roleinfo", description="Check role assignment info for a member"
    )
    async def role_info(
        self, interaction: discord.Interaction, member: discord.Member = None
    ):
        """Check role assignment info for a member"""
        # Check if user has admin role
        if not self.has_admin_role(interaction.user):
            await interaction.response.send_message(
                "❌ You need the Admin role to use this command!", ephemeral=True
            )
            return

        target = member or interaction.user

        # Get data from database
        data = self.get_user_role_info(target.id, interaction.guild.id)

        if not data:
            await interaction.response.send_message(
                f"❌ No role assignment data found for {target.display_name}"
            )
            return

        role = interaction.guild.get_role(self.target_role_id)

        # Database columns: id, guild_id, guild_name, user_id, user_name, user_display_name,
        # role_id, role_name, assigned_at, expires_at, removed_at, removal_reason, active, created_at
        embed = discord.Embed(
            title=f"🎭 Role Info: {target.display_name}", color=0x0099FF
        )
        embed.add_field(
            name="Role",
            value=role.mention if role else f"{data[7]} (Not found)",
            inline=True,
        )
        embed.add_field(
            name="Status",
            value="Active" if data[12] else "Inactive",
            inline=True,
        )

        # Convert string timestamps back to datetime for display
        assigned_at = datetime.fromisoformat(str(data[8]))
        embed.add_field(
            name="Assigned At",
            value=f"<t:{int(assigned_at.timestamp())}:F>",
            inline=False,
        )

        if data[12]:  # active
            expires_at = datetime.fromisoformat(str(data[9]))
            embed.add_field(
                name="Expires At",
                value=f"<t:{int(expires_at.timestamp())}:F>",
                inline=False,
            )
        elif data[10]:  # removed_at
            removed_at = datetime.fromisoformat(str(data[10]))
            embed.add_field(
                name="Removed At",
                value=f"<t:{int(removed_at.timestamp())}:F>",
                inline=False,
            )
            embed.add_field(
                name="Removal Reason",
                value=data[11] or "Manual",
                inline=True,
            )

        await interaction.response.send_message(embed=embed)

    @discord.app_commands.command(
        name="rolestats", description="Show statistics about role assignments"
    )
    async def role_stats(self, interaction: discord.Interaction):
        """Show statistics about role assignments"""
        # Check if user has admin role
        if not self.has_admin_role(interaction.user):
            await interaction.response.send_message(
                "❌ You need the Admin role to use this command!", ephemeral=True
            )
            return

        total_count, active_count = self.get_guild_stats(interaction.guild.id)
        active_users, inactive_users = self.get_guild_users(interaction.guild.id)

        if total_count == 0:
            await interaction.response.send_message(
                "❌ No role assignment data found for this server"
            )
            return

        embed = discord.Embed(title="📊 Role Assignment Statistics", color=0x0099FF)
        embed.add_field(name="Total Assignments", value=total_count, inline=True)
        embed.add_field(name="Currently Active", value=active_count, inline=True)
        embed.add_field(
            name="Expired/Removed", value=total_count - active_count, inline=True
        )

        role = interaction.guild.get_role(self.target_role_id)
        embed.add_field(
            name="Tracked Role",
            value=role.mention
            if role
            else f"Role ID: {self.target_role_id} (Not found)",
            inline=False,
        )

        # Add active users
        if active_users:
            active_list = []
            for user_display_name, assigned_at, expires_at in active_users:
                assigned_date = datetime.fromisoformat(str(assigned_at))
                expires_date = datetime.fromisoformat(str(expires_at))
                active_list.append(
                    f"• **{user_display_name}** - Assigned: <t:{int(assigned_date.timestamp())}:d>, Expires: <t:{int(expires_date.timestamp())}:d>"
                )

            # Limit to 10 users to avoid embed limits
            if len(active_list) > 10:
                active_text = (
                    "\n".join(active_list[:10])
                    + f"\n*... and {len(active_list) - 10} more*"
                )
            else:
                active_text = "\n".join(active_list)

            embed.add_field(
                name="👥 Active Users",
                value=active_text if active_text else "None",
                inline=False,
            )
        else:
            embed.add_field(name="👥 Active Users", value="None", inline=False)

        # Add recently removed users
        if inactive_users:
            inactive_list = []
            for (
                user_display_name,
                assigned_at,
                removed_at,
                removal_reason,
            ) in inactive_users:
                removed_date = datetime.fromisoformat(str(removed_at))
                reason = removal_reason or "Manual"
                inactive_list.append(
                    f"• **{user_display_name}** - Removed: <t:{int(removed_date.timestamp())}:d> ({reason})"
                )

            embed.add_field(
                name="🕒 Recently Removed (Last 5)",
                value="\n".join(inactive_list),
                inline=False,
            )

        await interaction.response.send_message(embed=embed)

    @discord.app_commands.command(
        name="forceexpiry", description="Manually check and remove expired roles"
    )
    async def force_expiry_check(self, interaction: discord.Interaction):
        """Force check for expired roles (admin only)"""
        # Check if user has admin role
        if not self.has_admin_role(interaction.user):
            await interaction.response.send_message(
                "❌ You need the Admin role to use this command!", ephemeral=True
            )
            return

        await interaction.response.defer()

        try:
            # Run the expiry check manually
            expired_assignments = self.get_expired_assignments()
            removed_count = 0

            for assignment in expired_assignments:
                (
                    guild_id,
                    user_id,
                    role_id,
                    user_name,
                    guild_name,
                    role_name,
                    assigned_at,
                ) = assignment

                if str(guild_id) != str(interaction.guild.id):
                    continue  # Only process current guild

                role = interaction.guild.get_role(int(role_id))
                if not role:
                    continue

                member = interaction.guild.get_member(int(user_id))
                if member and role in member.roles:
                    try:
                        await member.remove_roles(
                            role,
                            reason="Manual expiry check - Role expired after 1 year",
                        )
                        self.remove_role_assignment(user_id, guild_id, "manual_expiry")
                        removed_count += 1
                        print(
                            f"🕒 Manually removed expired role {role.name} from {member}"
                        )
                    except Exception as e:
                        print(f"Error removing role from {user_name}: {e}")

            embed = discord.Embed(
                title="🔍 Expiry Check Complete",
                color=0x00FF00 if removed_count > 0 else 0x0099FF,
            )
            embed.add_field(
                name="Expired Roles Removed",
                value=str(removed_count),
                inline=True,
            )
            embed.add_field(
                name="Status",
                value="✅ Check completed successfully",
                inline=True,
            )

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in manual expiry check: {e}")
            await interaction.followup.send(
                "❌ An error occurred during the expiry check."
            )


# Required function for cogs
async def setup(bot):
    await bot.add_cog(RoleManager(bot))
