
from datetime import datetime, timedelta

from config import BUFFER_MINUTES, TIMEZONE


def generate_schedule(tasks, available_slots):

    # Make independent copies so we don't modify original slots
    slot_cursors = [
        {
            "date": slot["date"],
            "start": slot["start"],
            "end": slot["end"],
            "next_available": slot["start"]
        }
        for slot in available_slots
    ]

    proposed_schedule = []
    unscheduled_tasks = []

    for task in tasks:

        duration = timedelta(
            minutes=task["estimated_duration"]
        )

        deadline = datetime.strptime(
            task["deadline"], "%Y-%m-%d %H:%M"
        ).replace(tzinfo=TIMEZONE)

        task_scheduled = False

        # Check available slots in chronological order
        for slot in slot_cursors:

            start_time = max(
                slot["next_available"],
                slot["start"]
            )

            end_time = start_time + duration

            # Check duration and deadline
            if (
                end_time <= slot["end"]
                and end_time <= deadline
            ):

                proposed_schedule.append({
                    "task_id": task["task_id"],
                    "title": task["title"],
                    "priority": task["priority"],
                    "date": slot["date"],
                    "start": start_time,
                    "end": end_time,
                    "deadline": task["deadline"],
                    "duration": task["estimated_duration"]
                })

                # Reserve 15 minutes before another task
                slot["next_available"] = (
                    end_time + timedelta(
                        minutes=BUFFER_MINUTES
                    )
                )

                task_scheduled = True
                break

        if not task_scheduled:

            unscheduled_tasks.append({
                "task_id": task["task_id"],
                "title": task["title"],
                "deadline": task["deadline"],
                "reason": (
                    "No continuous available slot "
                    "before the deadline."
                )
            })

    return proposed_schedule, unscheduled_tasks


def display_proposed_schedule(schedule, unscheduled):

    print("\nPROPOSED TASK SCHEDULE")
    print("=" * 55)

    if not schedule:
        print("No tasks could be scheduled.")

    for item in schedule:

        print("Task:", item["title"])
        print("Priority:", item["priority"])
        print("Date:", item["date"])
        print(
            "Time:",
            item["start"].strftime("%I:%M %p"),
            "-",
            item["end"].strftime("%I:%M %p")
        )
        print("Duration:", item["duration"], "minutes")
        print("-" * 55)

    print("\nTASKS REQUIRING ATTENTION")
    print("=" * 55)

    if not unscheduled:
        print("All tasks have a proposed slot.")

    for task in unscheduled:

        print("Task:", task["title"])
        print("Deadline:", task["deadline"])
        print("Reason:", task["reason"])
        print("-" * 55)

    print("\nTotal scheduled:", len(schedule))
    print("Total unscheduled:", len(unscheduled))
