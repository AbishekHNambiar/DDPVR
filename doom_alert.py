import os
import re
import requests
from playwright.sync_api import sync_playwright

BMS_URL = "https://in.bookmyshow.com/cinemas/CHEN/pvr-palazzo-the-nexus-vijaya-mall/buytickets/PVPZ/20261221"
PVR_URL = "https://www.pvrcinemas.com/cinemasessions/Chennai/PVR-Palazzo-The-Nexus-Vijaya-Mall/388"
TARGET_DATE = "20261221"
NTFY_TOPIC = os.environ["NTFY_TOPIC"]

MOVIES = [
    {"title": "Avengers: Doomsday", "keyword": "avengers"},
    {"title": "Dune", "keyword": "dune"},
]


def send_alert(title: str, message: str):
    resp = requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={"Title": title, "Priority": "urgent"},
        timeout=15,
    )
    print(f"ntfy alert status ({title}): {resp.status_code}")


def get_bms_text(context) -> str:
    page = context.new_page()
    try:
        page.goto(BMS_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(4000)

        if TARGET_DATE not in page.url:
            return ""

        body_text = page.inner_text("body").lower()
        date_is_live = "21\ndec" in body_text or "21 dec" in body_text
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
        if not re.search(r"\b21\s+mon\b|\bmon\s+21\b", body_text):
            return ""

        dec21_tab = page.locator("div, button, li, a").filter(
            has_text=re.compile(r"^\s*(dec\s*)?21\s*mon\s*$", re.I)
        ).first
        if dec21_tab.count() > 0:
            dec21_tab.click()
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

    for movie in MOVIES:
        title = movie["title"]
        keyword = movie["keyword"]

        if bms_text and keyword in bms_text:
            msg = f"🎟️ {title} booking is open on BookMyShow (Dec 21)!\n{BMS_URL}"
            print(msg)
            send_alert(f"{title} Booking is Open! (BMS)", msg)
        else:
            print(f"BMS [{title}]: Not open yet.")

        if pvr_text and keyword in pvr_text:
            msg = f"🎟️ {title} booking is open on PVR Cinemas (Dec 21)!\n{PVR_URL}"
            print(msg)
            send_alert(f"{title} Booking is Open! (PVR)", msg)
        else:
            print(f"PVR [{title}]: Not open yet.")
