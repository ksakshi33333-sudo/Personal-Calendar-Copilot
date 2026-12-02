
from datetime import datetime, date, time, timedelta

from config import (
    WORK_START,
    WORK_END,
    LUNCH_START,
    LUNCH_END,
    BUFFER_MINUTES,
    SCHEDULING_DAYS,
    WORKING_DAYS,
    TIMEZONE
)


def get_event_interval(event, current_date):

    start_value = event["start"]
    end_value = event["end"]

    day_start = datetime.combine(
        current_date, time.min, tzinfo=TIMEZONE
    )
    day_end = day_start + timedelta(days=1)

    # Handle all-day events
    if event["all_day"]:

        event_start = date.fromisoformat(start_value)
        event_end = date.fromisoformat(end_value)

        if event_start <= current_date < event_end:
            return day_start, day_end

        return None

    # Handle events with specific times
    event_start = datetime.fromisoformat(start_value)
    event_end = datetime.fromisoformat(end_value)

    if event_start.tzinfo is None:
        event_start = event_start.replace(tzinfo=TIMEZONE)
    else:
        event_start = event_start.astimezone(TIMEZONE)

    if event_end.tzinfo is None:
        event_end = event_end.replace(tzinfo=TIMEZONE)
    else:
        event_end = event_end.astimezone(TIMEZONE)

    # Check whether the event overlaps this date
    if event_start < day_end and event_end > day_start:

        return (
            max(event_start, day_start),
            min(event_end, day_end)
        )

    return None


def merge_intervals(intervals):

    if not intervals:
        return []

    intervals.sort(key=lambda interval: interval[0])

    merged = [intervals[0]]

    for start, end in intervals[1:]:

        previous_start, previous_end = merged[-1]

        if start <= previous_end:
            merged[-1] = (
                previous_start,
                max(previous_end, end)
            )
        else:
            merged.append((start, end))

    return merged


def find_available_slots(busy_events):

    available_slots = []

    now = datetime.now(TIMEZONE)
    today = now.date()

    for day_number in range(SCHEDULING_DAYS):

        current_date = today + timedelta(days=day_number)

        # Skip non-working days
        if current_date.weekday() not in WORKING_DAYS:
            continue

        work_start = datetime.combine(
            current_date, WORK_START, tzinfo=TIMEZONE
        )

        work_end = datetime.combine(
            current_date, WORK_END, tzinfo=TIMEZONE
        )

        # Do not suggest time slots in the past
        if current_date == today:
            minimum_start = now + timedelta(minutes=5)

    # Round up to the next 5-minute boundary
        rounded_minute = (
        (minimum_start.minute + 4) // 5
    ) * 5

        if rounded_minute == 60:
            minimum_start = (
            minimum_start.replace(
                minute=0,
                second=0,
                microsecond=0
            ) + timedelta(hours=1)
        )
        else:
            minimum_start = minimum_start.replace(
            minute=rounded_minute,
            second=0,
            microsecond=0
        )

        work_start = max(work_start, minimum_start)

        if work_start >= work_end:
            continue

        # Lunch break
        lunch_start = datetime.combine(
            current_date, LUNCH_START, tzinfo=TIMEZONE
        )

        lunch_end = datetime.combine(
            current_date, LUNCH_END, tzinfo=TIMEZONE
        )

        busy_intervals = [
            (lunch_start, lunch_end)
        ]

        # Add existing calendar events
        for event in busy_events:

            interval = get_event_interval(
                event, current_date
            )

            if interval is None:
                continue

            event_start, event_end = interval

            # Add buffer before and after existing events
            buffer = timedelta(minutes=BUFFER_MINUTES)

            buffered_start = max(
                event_start - buffer, work_start
            )

            buffered_end = min(
                event_end + buffer, work_end
            )

            busy_intervals.append(
                (buffered_start, buffered_end)
            )

        # Keep busy intervals within working hours
        clipped_intervals = []

        for start, end in busy_intervals:

            start = max(start, work_start)
            end = min(end, work_end)

            if start < end:
                clipped_intervals.append((start, end))

        merged_intervals = merge_intervals(
            clipped_intervals
        )

        # Find the free periods between busy intervals
        current_time = work_start

        for busy_start, busy_end in merged_intervals:

            if current_time < busy_start:
                available_slots.append({
                    "date": current_date,
                    "start": current_time,
                    "end": busy_start
                })

            current_time = max(current_time, busy_end)

        # Check the remaining time until the end of work
        if current_time < work_end:
            available_slots.append({
                "date": current_date,
                "start": current_time,
                "end": work_end
            })

    return available_slots


def display_available_slots(slots):

    print("\nAVAILABLE TIME SLOTS")
    print("=" * 50)

    if not slots:
        print("No available slots found.")
        return

    for slot in slots:

        print("Date:", slot["date"])
        print("Start:", slot["start"].strftime("%I:%M %p"))
        print("End:", slot["end"].strftime("%I:%M %p"))

        duration = (
            slot["end"] - slot["start"]
        ).total_seconds() / 60

        print("Duration:", int(duration), "minutes")
        print("-" * 50)
