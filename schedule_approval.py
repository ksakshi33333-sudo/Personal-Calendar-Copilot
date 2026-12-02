
def request_schedule_approval(schedule, unscheduled_tasks):
    if not schedule and not unscheduled_tasks:
        print("\nThere is no schedule to approve.")
        return False

    print("\n" + "=" * 55)
    print("SCHEDULE APPROVAL")
    print("=" * 55)

    print(f"Tasks with proposed slots: {len(schedule)}")
    print(f"Tasks requiring attention: {len(unscheduled_tasks)}")

    if unscheduled_tasks:
        print("\nSome tasks could not be scheduled.")
        print("Please review the attention list above.")

    print("\nDo you approve the complete proposed schedule?")
    response = input("Enter Yes or No: ").strip().lower()

    if response in ["yes", "y"]:
        print("\nSchedule approved successfully!")
        return True

    print("\nSchedule rejected. No calendar events will be created.")
    return False
