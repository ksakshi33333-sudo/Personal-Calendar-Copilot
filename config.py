
from datetime import time
from zoneinfo import ZoneInfo
import os

DATABASE_PATH = "data/tasks.db"

os.makedirs("data", exist_ok=True)

TIMEZONE = ZoneInfo("Asia/Kolkata")

# Monday to Friday
WORKING_DAYS = [0, 1, 2, 3, 4]

# Working hours
WORK_START = time(10, 0)
WORK_END = time(18, 0)

# Lunch break
LUNCH_START = time(13, 0)
LUNCH_END = time(14, 0)

# Buffer between scheduled tasks (minutes)
BUFFER_MINUTES = 15

# Scheduling horizon (days)
SCHEDULING_DAYS = 7
