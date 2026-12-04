import sqlite3
from datetime import datetime

from config import DATABASE_PATH


def get_connection():

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# 1. Create the tasks table

def initialize_database():

    connection = get_connection()
    cursor = connection.cursor()

    # Create tasks table if it does not exist
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (

            task_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            estimated_duration INTEGER NOT NULL,
            deadline TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            calendar_event_id TEXT,
            event_creation_status TEXT DEFAULT 'not_started',
            event_creation_error TEXT
        )
    """)

    # Safely add missing columns to existing databases
    cursor.execute("PRAGMA table_info(tasks)")
    existing_columns = [
        column["name"] for column in cursor.fetchall()
    ]

    new_columns = {
        "task_key": "TEXT",
        "calendar_event_id": "TEXT",
        "event_creation_status": "TEXT DEFAULT 'not_started'",
        "event_creation_error": "TEXT"
    }

    for column_name, column_type in new_columns.items():

        if column_name not in existing_columns:

            cursor.execute(
                f"ALTER TABLE tasks ADD COLUMN "
                f"{column_name} {column_type}"
            )
    # Generate task keys for existing tasks
    cursor.execute("""
        UPDATE tasks
        SET task_key = 'T' || printf('%03d', task_id)
        WHERE task_key IS NULL OR task_key = ''
    """)

    # Ensure every task key is unique
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_tasks_task_key
        ON tasks(task_key)
    """)

    connection.commit()
    connection.close()

    print("Task database initialized successfully!")



# 2. Add a new task
def add_task(title, description, duration, deadline, priority):

    if not title.strip():
        raise ValueError("Task title cannot be empty.")

    if duration <= 0:
        raise ValueError("Duration must be greater than zero.")

    if priority not in ["High", "Medium", "Low"]:
        raise ValueError("Priority must be High, Medium or Low.")

    # Validate deadline format
    try:
        deadline_datetime = datetime.strptime(
            deadline, "%Y-%m-%d %H:%M"
        )
    except ValueError as error:
        raise ValueError(
            "Invalid deadline format. Please use YYYY-MM-DD HH:MM."
        ) from error

    now = datetime.now()

    if deadline_datetime <= now:
        raise ValueError("Deadline must be in the future.")

    connection = get_connection()
    cursor = connection.cursor()

    # Check for duplicate tasks
    cursor.execute("""
        SELECT task_id
        FROM tasks
        WHERE LOWER(title) = LOWER(?)
        AND deadline = ?
        AND status != 'deleted'
    """, (title.strip(), deadline))

    existing_task = cursor.fetchone()

    if existing_task:
        connection.close()
        print(
            "Warning: A task with the same title "
            "and deadline already exists."
        )
        return None

    timestamp = now.isoformat()

    # Insert the new task
    cursor.execute("""
        INSERT INTO tasks (
            title,
            description,
            estimated_duration,
            deadline,
            priority,
            status,
            created_at,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)
    """, (
        title.strip(),
        description,
        duration,
        deadline,
        priority,
        timestamp,
        timestamp
    ))

    task_id = cursor.lastrowid
    task_key = f"T{task_id:03d}"

    cursor.execute("""
        UPDATE tasks
        SET task_key = ?
        WHERE task_id = ?
    """, (task_key, task_id))

    connection.commit()
    connection.close()

    print(
        f"Task added successfully!"
        f"\nTask Key: {task_key}"
    )

    return task_id


# 3. Fetch pending tasks
def get_pending_tasks():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM tasks
        WHERE status = 'pending'
        ORDER BY deadline ASC
    """)

    tasks = cursor.fetchall()

    connection.close()

    return tasks


# 4. Display all tasks
def display_tasks():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM tasks
        WHERE status != 'deleted'
        ORDER BY deadline ASC
    """)

    tasks = cursor.fetchall()

    connection.close()

    print("\nYOUR TASK LIST")
    print("=" * 50)

    if not tasks:
        print("No tasks found.")
        return

    for task in tasks:

        print("Task ID:", task["task_id"])
        print("Title:", task["title"])
        print("Duration:", task["estimated_duration"], "minutes")
        print("Deadline:", task["deadline"])
        print("Priority:", task["priority"])
        print("Status:", task["status"])
        print("-" * 50)


# 5. Mark a task as completed
def mark_task_completed(task_id):

    connection = get_connection()

    cursor = connection.cursor()

    timestamp = datetime.now().isoformat()

    cursor.execute("""
        UPDATE tasks
        SET status = 'completed',
            updated_at = ?
        WHERE task_id = ?
        AND status IN ('pending', 'scheduled')
    """, (timestamp, task_id))

    connection.commit()

    updated = cursor.rowcount

    connection.close()

    if updated:
        print("Task marked as completed!")
    else:
        print("Task not found or already completed.")


# 6. Record successful calendar event creation
def mark_task_scheduled(task_id, event_id):

    connection = get_connection()
    cursor = connection.cursor()

    timestamp = datetime.now().isoformat()

    cursor.execute("""
        UPDATE tasks
        SET status = 'scheduled',
            calendar_event_id = ?,
            event_creation_status = 'success',
            event_creation_error = NULL,
            updated_at = ?
        WHERE task_id = ?
        AND status = 'pending'
    """, (event_id, timestamp, task_id))

    connection.commit()
    updated = cursor.rowcount
    connection.close()

    return updated > 0


# 7. Record calendar event creation failure
def mark_event_creation_failed(task_id, error_message):

    connection = get_connection()
    cursor = connection.cursor()

    timestamp = datetime.now().isoformat()

    cursor.execute("""
        UPDATE tasks
        SET event_creation_status = 'failed',
            event_creation_error = ?,
            updated_at = ?
        WHERE task_id = ?
        AND status = 'pending'
    """, (str(error_message), timestamp, task_id))

    connection.commit()
    connection.close()

# 8. Get task details using task ID
def get_task_by_id(task_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM tasks
        WHERE task_id = ?
    """, (task_id,))

    task = cursor.fetchone()

    connection.close()

    return task

