
import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from task_manager import get_connection


TIMEZONE = ZoneInfo("Asia/Kolkata")
REMINDER_MINUTES = 15
ADVANCE_REMINDER_HOURS = 24
REMINDER_CHECK_INTERVAL_MINUTES = 5


def initialize_reminders_table():
    """Create a table to track reminders already displayed."""

    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            reminder_id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            reminder_type TEXT NOT NULL,
            reminder_key TEXT NOT NULL,
            sent_at TEXT NOT NULL,
            UNIQUE(task_id, reminder_type, reminder_key)
        )
    """)

    connection.commit()
    connection.close()


def reminder_already_sent(task_id, reminder_type, reminder_key):
    """Check whether this reminder has already been displayed."""

    connection = get_connection()

    result = connection.execute("""
        SELECT reminder_id
        FROM reminders
        WHERE task_id = ?
          AND reminder_type = ?
          AND reminder_key = ?
    """, (task_id, reminder_type, reminder_key)).fetchone()

    connection.close()

    return result is not None


def save_reminder(task_id, reminder_type, reminder_key):
    """Save a reminder so it is not displayed again."""

    connection = get_connection()

    cursor = connection.execute("""
        INSERT OR IGNORE INTO reminders (
            task_id, reminder_type, reminder_key, sent_at
        )
        VALUES (?, ?, ?, ?)
    """, (
        task_id,
        reminder_type,
        reminder_key,
        datetime.now(TIMEZONE).isoformat()
    ))

    connection.commit()
    saved = cursor.rowcount == 1
    connection.close()

    return saved


def check_task_reminders(service):
    """Check for upcoming task reminders and overdue tasks."""

    initialize_reminders_table()

    now = datetime.now(TIMEZONE)
    reminder_limit = now + timedelta(minutes=REMINDER_MINUTES)

    connection = get_connection()

    tasks = connection.execute("""
        SELECT *
        FROM tasks
        WHERE status IN ('scheduled', 'pending')
    """).fetchall()

    connection.close()

    print("\n" + "=" * 45)
    print("             TASK REMINDERS")
    print("=" * 45)

    reminders_found = False

    for task in tasks:

        task_id = task["task_id"]

        # Check overdue pending tasks
        if task["status"] == "pending":

            deadline = datetime.strptime(
                task["deadline"],
                "%Y-%m-%d %H:%M"
            ).replace(tzinfo=TIMEZONE)

            if deadline < now:

                reminder_key = deadline.isoformat()

                if save_reminder(
                    task_id, "overdue", reminder_key
                ):
                    print(
                        f"\nOVERDUE: {task['title']}"
                        f"\nDeadline: {task['deadline']}"
                    )
                    reminders_found = True

        # Check upcoming scheduled tasks
        elif task["status"] == "scheduled":

            event_id = task["calendar_event_id"]

            if not event_id:
                continue

            try:
                event = service.events().get(
                    calendarId="primary",
                    eventId=event_id
                ).execute()

                if event.get("status") == "cancelled":
                    continue

                start = event.get("start", {})

                if "dateTime" not in start:
                    continue

                event_start = datetime.fromisoformat(
                    start["dateTime"].replace("Z", "+00:00")
                ).astimezone(TIMEZONE)

                # Check 24-hour advance reminder
                advance_reminder_time = (
                    event_start - timedelta(hours=ADVANCE_REMINDER_HOURS)
                )

                advance_reminder_limit = (
                    now + timedelta(
                        minutes=REMINDER_CHECK_INTERVAL_MINUTES
                    )
                )

                if now <= advance_reminder_time <= advance_reminder_limit:

                    reminder_key = event_start.isoformat()

                    if save_reminder(
                        task_id, "24_hour", reminder_key
                    ):
                        print(
                            f"\n24-HOUR ADVANCE REMINDER: {task['title']}"
                            f"\nStarts at: "
                            f"{event_start.strftime('%d %b %Y, %I:%M %p')}"
                        )
                        reminders_found = True

                # Check existing 15-minute reminder
                if now < event_start <= reminder_limit:

                    reminder_key = event_start.isoformat()

                    if save_reminder(
                        task_id, "upcoming", reminder_key
                    ):
                        print(
                            f"\nUPCOMING TASK: {task['title']}"
                            f"\nStarts at: "
                            f"{event_start.strftime('%I:%M %p')}"
                        )
                        reminders_found = True

            except Exception as error:
                print(
                    f"Could not check reminder for "
                    f"{task['title']}: {error}"
                )

    if not reminders_found:
        print("\nNo new reminders.")

    print("\n" + "=" * 45)
