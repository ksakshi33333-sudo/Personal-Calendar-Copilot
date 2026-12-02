import os.path
from secrets import choice
from calendar_processor import (
    process_calendar_events,
    display_busy_events
)
from slot_finder import (
    find_available_slots,
    display_available_slots
)
from task_manager import (
    initialize_database,
    add_task,
    display_tasks,
    get_pending_tasks,
    mark_task_completed
)
from task_prioritizer import (
    prioritize_tasks,
    display_prioritized_tasks
)
from schedule_generator import (
    generate_schedule,
    display_proposed_schedule
)
from csv_importer import sync_tasks_from_csv
from reminder_manager import check_task_reminders
from daily_summary import display_daily_summary
from calendar_event_creator import create_calendar_events
from datetime import datetime, date, timedelta, timezone
from config import TIMEZONE
from slot_finder import get_event_interval
from schedule_approval import request_schedule_approval
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from config import (
    WORK_START,
    WORK_END,
    LUNCH_START,
    LUNCH_END,
    BUFFER_MINUTES,
    SCHEDULING_DAYS
)

print("Working hours:", WORK_START, "-", WORK_END)
print("Lunch:", LUNCH_START, "-", LUNCH_END)
print("Buffer:", BUFFER_MINUTES, "minutes")
print("Scheduling horizon:", SCHEDULING_DAYS, "days")

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]

def connect_google_calendar():

    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file(
            "token.json", SCOPES
        )

    if not creds or not creds.valid:

        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())

        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    service = build("calendar", "v3", credentials=creds)

    print("Google Calendar connected successfully!")

    return service

def fetch_calendar_events(service):

    events = []
    page_token = None

    while True:
        response = service.events().list(
            calendarId="primary",
            maxResults=2500,
            singleEvents=True,
            orderBy="startTime",
            timeMin=datetime.now(timezone.utc).isoformat(),
            pageToken=page_token
        ).execute()

        events.extend(response.get("items", []))
        page_token = response.get("nextPageToken")

        if not page_token:
            break

    print(f"\nTotal events fetched: {len(events)}")

    for event in events:
        print("\n-----------------------------")
        print("Title:", event.get("summary", "No title"))
        print("Start:", event.get("start"))
        print("End:", event.get("end"))
        print("Status:", event.get("status"))
        print("Availability:", event.get("transparency", "opaque"))
        print("Event type:", event.get("eventType"))

    return events



def check_schedule_availability(service, proposed_schedule):

    print("\n" + "=" * 55)
    print("RECHECKING GOOGLE CALENDAR AVAILABILITY")
    print("=" * 55)

    # Fetch the latest calendar events
    latest_events = fetch_calendar_events(service)

    # Process calendar events
    latest_busy_events = process_calendar_events(latest_events)

    conflicts = []
    expired_tasks = []

    now = datetime.now(TIMEZONE)
    buffer = timedelta(minutes=BUFFER_MINUTES)

    for task in proposed_schedule:

        task_start = task["start"]
        task_end = task["end"]
        task_date = task["date"]

        # Convert date string if necessary
        if isinstance(task_date, str):
            task_date = date.fromisoformat(task_date)

        # Check whether the proposed task has already started
        if task_start <= now:
            expired_tasks.append(task)
            continue

        # Compare against actual calendar events
        for event in latest_busy_events:

            interval = get_event_interval(event, task_date)

            if interval is None:
                continue

            event_start, event_end = interval

            # Apply the 15-minute buffer
            buffered_start = event_start - buffer
            buffered_end = event_end + buffer

            # Check for overlap
            if (
                task_start < buffered_end
                and task_end > buffered_start
            ):
                conflicts.append({
                    "task": task,
                    "event": event
                })
                break

    # Display expired proposals
    if expired_tasks:

        print("\nSome proposed task slots have already started:")

        for task in expired_tasks:
            print(f"Task: {task['title']}")

    # Display actual calendar conflicts
    if conflicts:

        print("\nCalendar conflicts detected!")

        for conflict in conflicts:
            task = conflict["task"]
            event = conflict["event"]

            print(f"Task: {task['title']}")
            print(f"Conflicting event: {event['title']}")

    # Final result
    if expired_tasks or conflicts:

        print("\nSchedule cannot proceed.")
        print("Please generate a new schedule and obtain approval again.")

        return False

    print("\nAll proposed task slots are still available!")

    return True

def run_scheduling_workflow(service):

    print("\nStarting scheduling workflow...")

    # 1. Fetch calendar events
    events = fetch_calendar_events(service)

    # 2. Process busy events
    busy_events = process_calendar_events(events)

    # 3. Find available slots
    available_slots = find_available_slots(busy_events)

    # 4. Get pending tasks
    pending_tasks = get_pending_tasks()

    if not pending_tasks:
        print("\nNo pending tasks found.")
        print("All existing tasks are already scheduled or completed.")
        return

    # 5. Prioritize tasks
    prioritized_tasks = prioritize_tasks(pending_tasks)

    # 6. Generate schedule
    proposed_schedule, unscheduled_tasks = generate_schedule(
        prioritized_tasks,
        available_slots
    )

    # 7. Display proposed schedule
    display_proposed_schedule(
        proposed_schedule,
        unscheduled_tasks
    )

    if not proposed_schedule:
        print("\nNo tasks could be scheduled.")
        return

    # 8. Request approval
    approved = request_schedule_approval(
        proposed_schedule,
        unscheduled_tasks
    )

    if not approved:
        print("\nSchedule was not approved.")
        return

    # 9. Recheck availability
    availability_confirmed = check_schedule_availability(
        service,
        proposed_schedule
    )

    if availability_confirmed:
        print("\nAll proposed slots are still available!")
        create_calendar_events(service, proposed_schedule)
    else:
        print("\nSome slots are no longer available.")
        print("Please generate a new schedule and obtain approval again.")


def display_menu():

    print("\n" + "=" * 45)
    print("       PERSONAL CALENDAR COPILOT")
    print("=" * 45)

    print("1. Add a new task")
    print("2. View all tasks")
    print("3. Generate schedule")
    print("4. View daily summary")
    print("5. Check reminders")
    print("6. Mark task as completed")
    print("7. Sync tasks from CSV")
    print("8. Exit")

    return input("\nEnter your choice: ").strip()


def run_menu(service):

    initialize_database()

    while True:

        choice = display_menu()

        
        if choice == "1":
            title = input("Enter task title: ").strip()

            if not title:
                print("Invalid input: Task title cannot be empty.")
                continue

            description = input("Enter description: ")

            duration_input = input("Enter duration in minutes: ")

            try:
                duration = int(duration_input)

                if duration <= 0:
                    print("Invalid input: Duration must be greater than zero.")
                    continue

            except ValueError:
                print("Invalid input: Duration must be a valid number.")
                continue

            deadline = input("Enter deadline (YYYY-MM-DD HH:MM): ").strip()

            priority = input(
                "Enter priority (High/Medium/Low): "
            ).strip().capitalize()

            try:
                add_task(title, description, duration, deadline, priority)

            except ValueError as e:
                print(f"Invalid input: {e}")


        elif choice == "2":
            display_tasks()

        elif choice == "3":
            run_scheduling_workflow(service)

        elif choice == "4":
            display_daily_summary(service)

        elif choice == "5":
            check_task_reminders(service)

        elif choice == "6":
            try:
                task_id = int(input("Enter task ID to mark completed: "))
                if task_id <= 0:
                    print("Task ID must be a positive number.")
                else:
                    mark_task_completed(task_id)

            except ValueError:
                print("Please enter a valid numeric task ID.")

        elif choice == "7":
               sync_tasks_from_csv()


        elif choice == "8":

            print("\nThank you for using Personal Calendar Copilot!")
            break

        else:
            print("\nInvalid choice. Please try again.")


if __name__ == "__main__":

    service = connect_google_calendar()

    run_menu(service)