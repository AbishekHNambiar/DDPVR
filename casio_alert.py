import os
import requests
from playwright.sync_api import sync_playwright

PRODUCT_URL = "https://casiostore.bhawar.com/products/casio-f-91w-1q-black-digital-unisex-watch"
NTFY_TOPIC = os.environ["NTFY_TOPIC"]


def send_alert(title: str, message: str):
    resp = requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={"Title": title, "Priority": "urgent"},
        timeout=15,
    )
    print(f"ntfy alert status ({title}): {resp.status_code}")


def is_in_stock() -> bool:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/128.0.0.0 Safari/537.36"
            )
        )
        page = context.new_page()
        try:
            page.goto(PRODUCT_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(4000)

            body_text = page.inner_text("body").lower()

            # Check if the page explicitly says "sold out" in the purchase area
            sold_out_btn = page.locator("button, a").filter(has_text="SOLD OUT")
            if sold_out_btn.count() > 0 and sold_out_btn.first.is_visible():
                return False

            # Confirm an active "Add to Cart" button is present
            add_to_cart_btn = page.locator("button, a").filter(has_text="ADD TO CART")
            if add_to_cart_btn.count() > 0 and add_to_cart_btn.first.is_visible():
                return True

            # Fallback check if "sold out" is completely gone from the product buttons
            return "sold out" not in body_text
        except Exception as e:
            print(f"Check error: {e}")
            return False
        finally:
            browser.close()


if __name__ == "__main__":
    # send_alert("Test Ping", "Casio F-91W-1 monitor test!")
    if is_in_stock():
        msg = f"⌚ Casio F-91W-1 is BACK IN STOCK at Bhawar!\n{PRODUCT_URL}"
        print(msg)
        send_alert("Casio F-91W-1 Back in Stock!", msg)
    else:
        print("Casio F-91W-1: Still sold out.")
