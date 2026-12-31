"""What day it is for the company. Every rule about dates asks here."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

COMPANY_TIME = ZoneInfo("America/Toronto")


def today() -> date:
    return datetime.now(COMPANY_TIME).date()
