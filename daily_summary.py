
from datetime import datetime
from zoneinfo import ZoneInfo

from task_manager import get_connection


TIMEZONE = ZoneInfo("Asia/Kolkata")


def get_all_tasks():
    """Retrieve all tasks from the SQLite database."""

    connection = get_connection()

    tasks = connection.execute("""
        SELECT *
        FROM tasks
        ORDER BY deadline
    """).fetchall()

    connection.close()

    return tasks


def get_calendar_event(service, event_id):
    """Retrieve a scheduled event from Google Calendar."""

    try:
        return service.events().get(
            calendarId="primary",
            eventId=event_id
        ).execute()

    except Exception as error:
        print(f"Could not retrieve calendar event: {error}")
        return None


def get_event_datetime(event):
    """Extract the event start date and time."""

    start = event.get("start", {})

    if "dateTime" in start:
        event_start = datetime.fromisoformat(
            start["dateTime"].replace("Z", "+00:00")
        )

        return event_start.astimezone(TIMEZONE)

    return datetime.combine(
        datetime.strptime(start["date"], "%Y-%m-%d").date(),
        datetime.min.time(),
        tzinfo=TIMEZONE
    )


def display_daily_summary(service):
    """Display today's, upcoming, pending, overdue and completed tasks."""

    now = datetime.now(TIMEZONE)
    today = now.date()

    tasks = get_all_tasks()

    todays_tasks = []
    upcoming_tasks = []
    pending_tasks = []
    overdue_tasks = []
    completed_tasks = []

    for task in tasks:

        status = task["status"]

        # Completed tasks
        if status == "completed":
            completed_tasks.append(task)
            continue

        # Pending and overdue tasks
        if status == "pending":
            pending_tasks.append(task)

            deadline = datetime.strptime(
                task["deadline"],
                "%Y-%m-%d %H:%M"
            ).replace(tzinfo=TIMEZONE)

            if deadline < now:
                overdue_tasks.append(task)

            continue

        # Scheduled tasks
        if status == "scheduled":

            event_id = task["calendar_event_id"]

            if not event_id:
                continue

            event = get_calendar_event(service, event_id)

            if not event or event.get("status") == "cancelled":
                continue

            event_start = get_event_datetime(event)

            if event_start.date() == today:
                todays_tasks.append((task, event_start))

            elif event_start.date() > today:
                upcoming_tasks.append((task, event_start))

    # Display today's tasks
    print("\n" + "=" * 45)
    print("             DAILY SUMMARY")
    print("=" * 45)

    print(f"\nDate: {today}")

    print("\n--- TODAY'S SCHEDULED TASKS (AWAITING COMPLETION) ---")

    todays_tasks.sort(key=lambda item: item[1])

    if todays_tasks:
        for task, event_start in todays_tasks:
            print(
                f"{event_start.strftime('%I:%M %p')} - "
                f"{task['title']} ({task['priority']} Priority) "
                f"[Scheduled - Awaiting Completion]"
            )
    else:
        print("No tasks scheduled for today.")

    # Display upcoming tasks
    print("\n--- UPCOMING SCHEDULED TASKS (AWAITING COMPLETION) ---")

    upcoming_tasks.sort(key=lambda item: item[1])

    if upcoming_tasks:
        for task, event_start in upcoming_tasks:
            print(
                f"{event_start.strftime('%d %b %Y, %I:%M %p')} - "
                f"{task['title']}"
                f"[Scheduled - Awaiting Completion]"
            )
    else:
        print("No upcoming scheduled tasks.")

    # Display pending tasks
    print("\n--- UNSCHEDULED TASKS (PENDING) ---")

    if pending_tasks:
        for task in pending_tasks:
            print(
                f"{task['title']} | "
                f"Deadline: {task['deadline']} | "
                f"Priority: {task['priority']}"
            )
    else:
        print("No pending tasks.")

    # Display overdue tasks
    print("\n--- OVERDUE TASKS ---")

    if overdue_tasks:
        for task in overdue_tasks:
            print(
                f"{task['title']} | "
                f"Deadline: {task['deadline']}"
            )
    else:
        print("No overdue tasks.")

    # Display completed tasks
    print("\n--- COMPLETED TASKS ---")

    if completed_tasks:
        for task in completed_tasks:
            print(task["title"])
    else:
        print("No completed tasks.")

    print("\n" + "=" * 45)
