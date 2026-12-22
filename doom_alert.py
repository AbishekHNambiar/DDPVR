import os
import re
import requests
from playwright.sync_api import sync_playwright

TARGET_DATE = "20261227"  # Sun, Dec 27, 2026
TARGET_DATE_LABEL = "27 Dec"
PVR_DAY_REGEX = r"\b27\s+sun\b|\bsun\s+27\b"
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
        date_is_live = (
            TARGET_DATE_LABEL.lower().replace(" ", "\n") in body_text
            or TARGET_DATE_LABEL.lower() in body_text
        )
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

        # Click the 27 Sun tab
        tab = page.locator("div, button, li, a").filter(
            has_text=re.compile(rf"^\s*(dec\s*)?{PVR_DAY_REGEX}\s*$", re.I)
        ).first
        if tab.count() > 0:
            tab.click()
            page.wait_for_timeout(3000)
            body_text = page.inner_text("body").lower()

        return MOVIE_KEYWORD in body_text
    except Exception as e:
        print(f"PVR check error: {e}")
        return False
    finally:
        page.close()


if __name__ == "__main__":
    # send_alert("Test Ping", "Dune monitor test from GitHub!")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/128.0.0.0 Safari/537.36"
            )
        )
        try:
            bms_live = check_bms(context)
            pvr_live = check_pvr(context)
        finally:
            browser.close()

    if bms_live:
        msg = f"🎟️ {MOVIE_TITLE} booking is open on BookMyShow ({TARGET_DATE_LABEL})!\n{BMS_URL}"
        print(msg)
        send_alert(f"{MOVIE_TITLE} Open! (BMS)", msg)
    else:
        print(f"BMS [{MOVIE_TITLE} - {TARGET_DATE_LABEL}]: Not open yet.")

    if pvr_live:
        msg = f"🎟️ {MOVIE_TITLE} booking is open on PVR Cinemas ({TARGET_DATE_LABEL})!\n{PVR_URL}"
        print(msg)
        send_alert(f"{MOVIE_TITLE} Open! (PVR)", msg)
    else:
        print(f"PVR [{MOVIE_TITLE} - {TARGET_DATE_LABEL}]: Not open yet.")
