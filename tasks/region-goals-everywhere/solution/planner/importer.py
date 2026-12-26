"""Reads goals from a CSV file."""
import csv
import io


def import_goals(plan, text: str) -> int:
    """Set the goals in a CSV file with the columns region and goal. Returns how many were set."""
    goals = {}
    for row in csv.DictReader(io.StringIO(text)):
        if row["goal"].strip():
            goals[row["region"].strip()] = float(row["goal"])
    plan.set_goals(goals)
    return len(goals)
