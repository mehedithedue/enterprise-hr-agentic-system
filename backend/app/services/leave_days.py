from collections.abc import Collection
from datetime import date, timedelta


def count_working_days(first: date, last: date, holidays: Collection[date]) -> int:
    """Both ends count. Weekends and holidays don't."""
    days = (first + timedelta(days=n) for n in range((last - first).days + 1))
    return sum(day.weekday() < 5 and day not in holidays for day in days)
