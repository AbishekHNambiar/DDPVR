import os
import re
import requests
from playwright.sync_api import sync_playwright

TARGET_DATE = "20261222"  # Tue, Dec 22, 2026
TARGET_DATE_LABEL = "22 Dec"
PVR_DAY_REGEX = r"\b22\s+tue\b|\btue\s+22\b"

BMS_URL = f"https://in.bookmyshow.com/cinemas/chennai/pvr-palazzo-the-nexus-vijaya-mall/buytickets/PVPZ/{TARGET_DATE}"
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


def is_doomsday_english_live(body_text: str) -> bool:
    """
    Checks if 'english' appears closely after 'avengers' (within ~120 chars),
    so Dune's 'English' label or another movie won't cause a false alarm.
    """
    matches = re.finditer(r"avengers[^\n]*(?:\n[^\n]*){0,4}", body_text)
    for m in matches:
        snippet = m.group(0)
        if re.search(r"\benglish\b", snippet):
            return True
    return False


def get_bms_text(context) -> str:
    page = context.new_page()
    try:
        page.goto(BMS_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(4000)

        if TARGET_DATE not in page.url:
            return ""

        body_text = page.inner_text("body").lower()
        date_is_live = (
            TARGET_DATE_LABEL.lower().replace(" ", "\n") in body_text
            or TARGET_DATE_LABEL.lower() in body_text
        )
        return body_text if date_is_live else ""
    except Exception as e:
        print(f"BMS check error: {e}")
        return ""
    finally:
        page.close()


def get_pvr_text(context) -> str:
    page = context.new_page()
    try:
        page.goto(PVR_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)

        body_text = page.inner_text("body").lower()
        if not re.search(PVR_DAY_REGEX, body_text):
            return ""

        tab = page.locator("div, button, li, a").filter(
            has_text=re.compile(rf"^\s*(dec\s*)?{PVR_DAY_REGEX}\s*$", re.I)
        ).first
        if tab.count() > 0:
            tab.click()
            page.wait_for_timeout(3000)
            body_text = page.inner_text("body").lower()

        return body_text
    except Exception as e:
        print(f"PVR check error: {e}")
        return ""
    finally:
        page.close()


if __name__ == "__main__":
    # send_alert("Test Ping", "Test ping from GitHub!")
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
            bms_text = get_bms_text(context)
            pvr_text = get_pvr_text(context)
        finally:
            browser.close()

    if bms_text and is_doomsday_english_live(bms_text):
        msg = f"🎟️ Avengers: Doomsday (ENGLISH) is open on BookMyShow ({TARGET_DATE_LABEL})!\n{BMS_URL}"
        print(msg)
        send_alert("Doomsday ENGLISH Open! (BMS)", msg)
    else:
        print(f"BMS [Avengers: Doomsday - English - {TARGET_DATE_LABEL}]: Not open yet.")

    if pvr_text and is_doomsday_english_live(pvr_text):
        msg = f"🎟️ Avengers: Doomsday (ENGLISH) is open on PVR Cinemas ({TARGET_DATE_LABEL})!\n{PVR_URL}"
        print(msg)
        send_alert("Doomsday ENGLISH Open! (PVR)", msg)
    else:
        print(f"PVR [Avengers: Doomsday - English - {TARGET_DATE_LABEL}]: Not open yet.")
