from main import connect_google_calendar
from reminder_manager import check_task_reminders
from task_manager import initialize_database


def main():

    print("\nRunning automatic reminder check...")

    # Initialize database
    initialize_database()

    # Connect to Google Calendar
    service = connect_google_calendar()

    # Check task reminders
    check_task_reminders(service)


if __name__ == "__main__":
    main()