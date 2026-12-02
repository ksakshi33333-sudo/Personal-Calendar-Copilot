
from datetime import datetime


PRIORITY_ORDER = {
    "High": 1,
    "Medium": 2,
    "Low": 3
}


def prioritize_tasks(tasks):

    tasks = list(tasks)

    sorted_tasks = sorted(
        tasks,
        key=lambda task: (
            datetime.strptime(
                task["deadline"], "%Y-%m-%d %H:%M"
            ),
            PRIORITY_ORDER[task["priority"]]
        )
    )

    return sorted_tasks


def display_prioritized_tasks(tasks):

    print("\nPRIORITIZED TASK LIST")
    print("=" * 50)

    if not tasks:
        print("No pending tasks to prioritize.")
        return

    for index, task in enumerate(tasks, start=1):

        print(f"Rank: {index}")
        print("Task:", task["title"])
        print("Deadline:", task["deadline"])
        print("Priority:", task["priority"])
        print("Duration:", task["estimated_duration"], "minutes")
        print("-" * 50)
