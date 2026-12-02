import csv
from datetime import datetime
from pathlib import Path

from task_manager import add_task, get_connection


CSV_FILE = Path("data/tasks.csv")

REQUIRED_COLUMNS = [
    "task_key",
    "title",
    "description",
    "duration",
    "deadline",
    "priority"
]


def validate_task(row):

    title = (row.get("title") or "").strip()

    if not title:
        raise ValueError("Task title cannot be empty.")

    try:
        duration = int(row.get("duration", ""))
    except (ValueError, TypeError):
        raise ValueError("Duration must be a whole number.")

    if duration <= 0:
        raise ValueError("Duration must be greater than zero.")

    deadline = (row.get("deadline") or "").strip()

    try:
        deadline_datetime = datetime.strptime(
            deadline, "%Y-%m-%d %H:%M"
        )
    except ValueError:
        raise ValueError(
            "Invalid deadline. Use YYYY-MM-DD HH:MM."
        )

    if deadline_datetime <= datetime.now():
        raise ValueError("Deadline must be in the future.")

    priority = (row.get("priority") or "").strip().capitalize()

    if priority not in ["High", "Medium", "Low"]:
        raise ValueError("Priority must be High, Medium or Low.")

    description = (row.get("description") or "").strip()

    return title, description, duration, deadline, priority


def get_task_by_key(task_key):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM tasks WHERE task_key = ?",
        (task_key,)
    )

    task = cursor.fetchone()
    connection.close()

    return task


def update_existing_task(task_key, row):

    title, description, duration, deadline, priority = (
        validate_task(row)
    )

    task = get_task_by_key(task_key)

    if task is None:
        raise ValueError("Task Key does not exist in the database.")

    if task["status"] != "pending":
        raise ValueError(
            f"Task cannot be updated because its status is "
            f"'{task['status']}'."
        )

    connection = get_connection()
    cursor = connection.cursor()

    # Prevent duplicate title and deadline combinations
    cursor.execute("""
        SELECT task_id
        FROM tasks
        WHERE LOWER(title) = LOWER(?)
        AND deadline = ?
        AND task_id != ?
        AND status != 'deleted'
    """, (title, deadline, task["task_id"]))

    duplicate = cursor.fetchone()

    if duplicate:
        connection.close()
        raise ValueError("Another task has the same title and deadline.")

    timestamp = datetime.now().isoformat()

    cursor.execute("""
        UPDATE tasks
        SET title = ?,
            description = ?,
            estimated_duration = ?,
            deadline = ?,
            priority = ?,
            updated_at = ?
        WHERE task_key = ?
        AND status = 'pending'
    """, (
        title,
        description,
        duration,
        deadline,
        priority,
        timestamp,
        task_key
    ))

    connection.commit()
    connection.close()

    return True


def sync_tasks_from_csv():

    if not CSV_FILE.exists():
        print("Error: data/tasks.csv was not found.")
        return

    with CSV_FILE.open(
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            print("Error: CSV file is empty.")
            return

        reader.fieldnames = [
            name.strip().lower()
            for name in reader.fieldnames
        ]

        missing_columns = [
            column for column in REQUIRED_COLUMNS
            if column not in reader.fieldnames
        ]

        if missing_columns:
            print("Missing CSV columns:", missing_columns)
            return

        rows = list(reader)
        fieldnames = reader.fieldnames

    total = 0
    added = 0
    updated = 0
    skipped = 0
    errors = []
    seen_keys = set()

    print("\nStarting CSV task synchronization...")

    for row_number, row in enumerate(rows, start=2):

        if not any(
            str(value or "").strip()
            for value in row.values()
        ):
            continue

        total += 1

        task_key = (row.get("task_key") or "").strip()

        if task_key and task_key in seen_keys:
            skipped += 1
            errors.append(
                f"Row {row_number}: Duplicate Task Key {task_key}."
            )
            continue

        if task_key:
            seen_keys.add(task_key)

        try:

            if task_key:

                update_existing_task(task_key, row)
                updated += 1

                print(f"Updated: {task_key} - {row['title']}")

            else:

                title, description, duration, deadline, priority = (
                    validate_task(row)
                )

                new_task_id = add_task(
                    title,
                    description,
                    duration,
                    deadline,
                    priority
                )

                if new_task_id is None:
                    skipped += 1
                    errors.append(
                        f"Row {row_number}: Duplicate task - {title}"
                    )
                    continue

                connection = get_connection()
                cursor = connection.cursor()

                cursor.execute("""
                    SELECT task_key
                    FROM tasks
                    WHERE task_id = ?
                """, (new_task_id,))

                result = cursor.fetchone()
                connection.close()

                generated_key = result["task_key"]

                row["task_key"] = generated_key
                seen_keys.add(generated_key)

                added += 1

                print(
                    f"Added: {generated_key} - {title}"
                )

        except (ValueError, TypeError, KeyError) as error:

            skipped += 1

            errors.append(
                f"Row {row_number}: {error}"
            )

    # Write newly generated Task Keys back into the CSV
    with CSV_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(rows)

    print("\n" + "=" * 45)
    print("          CSV SYNC REPORT")
    print("=" * 45)

    print("Total rows processed:", total)
    print("New tasks added:", added)
    print("Existing tasks updated:", updated)
    print("Rows skipped:", skipped)

    if errors:
        print("\nSYNC DETAILS:")

        for error in errors:
            print("-", error)

    print("\nCSV synchronization completed.")
    print("=" * 45)