import os
import re
import requests
from playwright.sync_api import sync_playwright

TARGET_DATE = "20270101"  # Fri, Jan 1, 2027
TARGET_DATE_LABEL = "1 Jan"
BMS_DATE_REGEX = r"\b0?1[\s\n]+jan\b"
PVR_DAY_REGEX = r"\b0?1\s+fri\b|\bfri\s+0?1\b"
MOVIE_TITLE = "Dune: Part Three"
MOVIE_KEYWORD = "dune"

BMS_URL = f"https://in.bookmyshow.com/cinemas/CHEN/pvr-palazzo-the-nexus-vijaya-mall/buytickets/PVPZ/{TARGET_DATE}"
PVR_URL = "https://www.pvrcinemas.com/cinemasessions/Chennai/PVR-Palazzo-The-Nexus-Vijaya-Mall/388"
NTFY_TOPIC = os.environ["NTFY_TOPIC"]


def send_alert(title: str, message: str):
    resp = requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={"Title": title, "Priority": "urgent"},
        timeout=15,
    )
    print(f"ntfy alert status ({title}): {resp.status_code}")


def check_bms(context) -> bool:
    page = context.new_page()
    try:
        page.goto(BMS_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(4000)

        if TARGET_DATE not in page.url:
            return False

        body_text = page.inner_text("body").lower()
        date_is_live = bool(re.search(BMS_DATE_REGEX, body_text))
        if not date_is_live:
            return False

        # Ignore the bottom footer ("MOVIES NOW SHOWING") so Dune there won't trigger a false alarm
        showtimes_area = body_text.split("movies now showing")[0]
        return MOVIE_KEYWORD in showtimes_area
    except Exception as e:
        print(f"BMS check error: {e}")
        return False
    finally:
        page.close()


def check_pvr(context) -> bool:
    page = context.new_page()
    try:
        page.goto(PVR_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)

        body_text = page.inner_text("body").lower()
        if not re.search(PVR_DAY_REGEX, body_text):
            return False

        # Click the 1 Fri tab (matches "1 Fri", "01 Fri", "Jan 1 Fri", etc.)
