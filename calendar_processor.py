
from datetime import datetime


def process_calendar_events(events):

    busy_events = []

    for event in events:

        # Ignore cancelled events
        if event.get("status") == "cancelled":
            continue

        # Ignore office location events
        if event.get("eventType") == "workingLocation":
            continue

        # Ignore events marked as Free
        if event.get("transparency") == "transparent":
            continue

        # Tentative and out-of-office events are unavailable
        event_type = event.get("eventType", "default")

        start = event.get("start", {})
        end = event.get("end", {})

        busy_event = {
            "title": event.get("summary", "No title"),
            "start": start.get("dateTime", start.get("date")),
            "end": end.get("dateTime", end.get("date")),
            "all_day": "date" in start,
            "event_type": event_type
        }

        busy_events.append(busy_event)

    return busy_events


def display_busy_events(busy_events):

    print("\nBUSY CALENDAR EVENTS")
    print("=" * 40)

    for event in busy_events:

        print("Title:", event["title"])
        print("Start:", event["start"])
        print("End:", event["end"])
        print("All day:", event["all_day"])
        print("-" * 40)

    print("Total busy events:", len(busy_events))
