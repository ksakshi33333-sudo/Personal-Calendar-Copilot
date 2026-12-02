
from task_manager import (
    get_task_by_id,
    mark_task_scheduled,
    mark_event_creation_failed
)


def find_existing_calendar_event(service, task_id):
    """
    Check whether Google Calendar already contains an event
    created for this task.
    """

    response = service.events().list(
        calendarId="primary",
        privateExtendedProperty=f"copilot_task_id={task_id}",
        showDeleted=False,
        maxResults=10
    ).execute()

    events = response.get("items", [])

    if events:
        return events[0]

    return None


def create_calendar_events(service, proposed_schedule):
    """
    Create approved task events in Google Calendar
    and update their status in SQLite.
    """

    print("\nGOOGLE CALENDAR EVENT CREATION")

    for task in proposed_schedule:

        task_id = task["task_id"]

        try:
            # 1. Check task details in SQLite
            existing_task = get_task_by_id(task_id)

            if existing_task is None:
                print(f"Task {task_id} not found in database.")
                continue

            # 2. Check whether the database already has an event ID
            if existing_task["calendar_event_id"]:
                print(
                    f"Skipping '{task['title']}': "
                    "an event is already linked to this task."
                )
                continue

            # 3. Check Google Calendar to prevent duplicate events
            existing_event = find_existing_calendar_event(
                service, task_id
            )

            if existing_event:
                mark_task_scheduled(
                    task_id,
                    existing_event["id"]
                )

                print(
                    f"Existing event found for '{task['title']}'. "
                    "Database updated."
                )
                continue

            # 4. Prepare the Google Calendar event
            event_body = {
                "summary": task["title"],
                "description": (
                    "Scheduled by Personal Calendar Copilot.\n"
                    f"Task ID: {task_id}"
                ),
                "start": {
                    "dateTime": task["start"].isoformat(),
                    "timeZone": "Asia/Kolkata"
                },
                "end": {
                    "dateTime": task["end"].isoformat(),
                    "timeZone": "Asia/Kolkata"
                },
                "extendedProperties": {
                    "private": {
                        "copilot_task_id": str(task_id)
                    }
                }
            }

            # 5. Create the event in Google Calendar
            created_event = service.events().insert(
                calendarId="primary",
                body=event_body
            ).execute()

            # 6. Save the event ID in SQLite
            saved = mark_task_scheduled(
                task_id,
                created_event["id"]
            )

            if saved:
                print(
                    f"Successfully created: {task['title']}"
                )
                print(f"Calendar Event ID: {created_event['id']}")
            else:
                print(
                    f"Event created for '{task['title']}', "
                    "but the database status was not updated. "
                    "Please review this task."
                )

        except Exception as error:
            mark_event_creation_failed(task_id, str(error))

            print(
                f"Failed to create event for '{task['title']}': "
                f"{error}"
            )
