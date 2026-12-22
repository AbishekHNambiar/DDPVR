import os
import requests
from playwright.sync_api import sync_playwright

BHAWAR_URL = "https://casiostore.bhawar.com/products/casio-f-91w-1q-black-digital-unisex-watch"
FLIPKART_URL = "https://www.flipkart.com/casio-d002-youth-digital-f-91w-1q-watch-men/p/itm0dbd35985f508"
AMAZON_URL = "https://www.amazon.in/dp/B00HFPIIOI?lv=shuf&channelId=415&plpRedirect=mhFallback&th=1"
MYNTRA_URL = "https://www.myntra.com/watches/casio/casio-vintage-series-f-91w-1q-grey-digital-dial-resin-d002/251022/buy"
TATACLIQ_URL = "https://www.tatacliq.com/casio-f-91w-1dg-d002-vintage-collection-digital-watch/p-mp000000000697465"

NTFY_TOPIC = os.environ["NTFY_TOPIC"]


def send_alert(title: str, message: str):
    resp = requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={"Title": title, "Priority": "urgent"},
        timeout=15,
    )
    print(f"ntfy alert status ({title}): {resp.status_code}")


def check_bhawar(context) -> bool:
    page = context.new_page()
    try:
        page.goto(BHAWAR_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(4000)

        sold_out_btn = page.locator("button, a").filter(has_text="SOLD OUT")
        if sold_out_btn.count() > 0 and sold_out_btn.first.is_visible():
            return False

        add_to_cart_btn = page.locator("button, a").filter(has_text="ADD TO CART")
        if add_to_cart_btn.count() > 0 and add_to_cart_btn.first.is_visible():
            return True

        return False
    except Exception as e:
        print(f"Bhawar check error: {e}")
        return False
    finally:
        page.close()


def check_flipkart(context) -> bool:
    page = context.new_page()
    try:
        page.goto(FLIPKART_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)

        body_text = page.inner_text("body").lower()

        notify_btn = page.locator("button").filter(has_text="Notify Me")
        if notify_btn.count() > 0 and notify_btn.first.is_visible():
            return False

        if "coming soon" in body_text or "currently out of stock" in body_text:
            return False

        buy_btn = page.locator("button").filter(has_text="Buy Now")
        cart_btn = page.locator("button").filter(has_text="Add to cart")
        if (buy_btn.count() > 0 and buy_btn.first.is_visible()) or (
            cart_btn.count() > 0 and cart_btn.first.is_visible()
        ):
            return True

        return False
    except Exception as e:
        print(f"Flipkart check error: {e}")
        return False
    finally:
        page.close()


def check_amazon(context) -> bool:
    page = context.new_page()
    try:
        page.goto(AMAZON_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)

        body_text = page.inner_text("body").lower()

        if "enter the characters you see below" in body_text:
            print("Amazon: Blocked by CAPTCHA on this run.")
            return False

        if "currently unavailable" in body_text:
            return False

        add_btn = page.locator("#add-to-cart-button, #buy-now-button")
        if add_btn.count() > 0 and add_btn.first.is_visible():
            return True

        return False
    except Exception as e:
        print(f"Amazon check error: {e}")
        return False
    finally:
        page.close()


def check_myntra(context) -> bool:
    page = context.new_page()
    try:
        page.goto(MYNTRA_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)

        body_text = page.inner_text("body").lower()

        # Myntra shows "This product is currently sold out" and an "OUT OF STOCK" button
        if "currently sold out" in body_text or "out of stock" in body_text:
            return False

        add_to_bag = page.locator("div, button").filter(has_text="ADD TO BAG")
        if add_to_bag.count() > 0 and add_to_bag.first.is_visible():
            return True

        return False
    except Exception as e:
        print(f"Myntra check error: {e}")
        return False
    finally:
        page.close()


def check_tatacliq(context) -> bool:
    page = context.new_page()
    try:
        page.goto(TATACLIQ_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)

        body_text = page.inner_text("body").lower()

        # Tata CLiQ shows an "Out of Stock" badge when unavailable
        if "out of stock" in body_text:
            return False

        buy_btn = page.locator("button, div").filter(has_text="ADD TO BAG")
        buy_now_btn = page.locator("button, div").filter(has_text="BUY NOW")
        if (buy_btn.count() > 0 and buy_btn.first.is_visible()) or (
            buy_now_btn.count() > 0 and buy_now_btn.first.is_visible()
        ):
            return True

        return False
    except Exception as e:
        print(f"Tata CLiQ check error: {e}")
        return False
    finally:
        page.close()


if __name__ == "__main__":
    # send_alert("Test Ping", "5-store Casio F-91W-1 monitor test!")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/128.0.0.0 Safari/537.36"
            ),
            locale="en-IN",
        )
        try:
            stores = [
                ("Bhawar Casio", BHAWAR_URL, check_bhawar(context)),
                ("Flipkart", FLIPKART_URL, check_flipkart(context)),
                ("Amazon India", AMAZON_URL, check_amazon(context)),
                ("Myntra", MYNTRA_URL, check_myntra(context)),
                ("Tata CLiQ", TATACLIQ_URL, check_tatacliq(context)),
            ]
        finally:
            browser.close()

    for name, url, in_stock in stores:
        if in_stock:
            msg = f"⌚ Casio F-91W-1 is BACK IN STOCK on {name}!\n{url}"
            print(msg)
            send_alert(f"Casio F-91W-1 IN STOCK ({name})!", msg)
        else:
            print(f"{name}: Still out of stock.")
