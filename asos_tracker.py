import time
import requests
from bs4 import BeautifulSoup
import telebot

# === CONFIG ===
TOKEN = "8588678719:AAGtIx6Y-ehpHQg_WTS2mmp4byNNpQQG-K0"        # paste your BotFather token in quotes
CHAT_ID = 6777294608          # paste your chat id as an integer (no quotes)
CHECK_EVERY_MINUTES = 10        # how often to check
RETRY_ATTEMPTS = 3              # per-cycle retries on timeout
REQUEST_TIMEOUT = 30            # seconds

# Name → URL (you can add more)
PRODUCTS = {
    "Weekday Kia Coat - Mole Melange":
        "https://www.asos.com/weekday/weekday-kia-wool-blend-oversized-coat-with-tie-waist-detail-in-mole-melange/prd/209080239",
    "Weekday Kia Coat - Black":
        "https://www.asos.com/weekday/weekday-kia-wool-blend-oversized-coat-with-tie-waist-detail-in-black/prd/209080855",
    "Weekday Simon Zip Hoodie - Black":
        "https://www.asos.com/weekday/weekday-simon-zip-through-hoodie-in-black-in-scuba-style-fabric/prd/206803051",
    "Weekday Simon Zip Hoodie - Grey Melange":
        "https://www.asos.com/weekday/weekday-simon-zip-through-hoodie-in-grey-melange-in-scuba-style-fabric/prd/206130463",
}

bot = telebot.TeleBot(TOKEN)

def fetch_html(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
    }
    last_err = None
    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            return requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT).text
        except requests.exceptions.Timeout as e:
            print(f"Timeout {attempt}/{RETRY_ATTEMPTS} for {url}. Retrying...")
            last_err = e
            time.sleep(15)
        except Exception as e:
            print(f"Request error for {url}: {e}")
            return None
    print(f"Gave up on {url} after {RETRY_ATTEMPTS} timeouts: {last_err}")
    return None

def parse_asos_price_and_sale(html):
    if not html:
        return "Unknown", False
    soup = BeautifulSoup(html, "html.parser")

    # Primary selectors (ASOS commonly uses these testids)
    current = soup.find("span", {"data-testid": "current-price"})
    was = soup.find("span", {"data-testid": "was-price"})

    # Fallbacks in case ASOS tweaks markup
    if not current:
        current = soup.find("span", class_="product-price-current") or \
                  soup.find("span", class_="price")

    # Extract text
    price_text = current.get_text(strip=True) if current else "Unknown"
    on_sale = was is not None
    return price_text, on_sale

def main():
    last_price = {}
    last_sale = {}

    try:
        bot.send_message(CHAT_ID, "🛍 Tracking started for your ASOS items. I’ll notify you on price or sale changes.")
    except Exception as e:
        print("Could not send startup message:", e)

    while True:
        for name, url in PRODUCTS.items():
            # strip off any # or tracking bits just in case
            base_url = url.split("#", 1)[0]
            html = fetch_html(base_url)
            price, on_sale = parse_asos_price_and_sale(html)

            print(f"Checked: {name} → {price} | sale={on_sale}")

            if price == "Unknown":
                # skip noisy alerts when page didn’t load/parse
                continue

            changed = (
                name not in last_price or
                price != last_price[name] or
                on_sale != last_sale.get(name, False)
            )
            if changed:
                msg = f"{name} update:\n{base_url}\nCurrent price: {price}"
                if on_sale:
                    msg += "\n🔥 It’s on SALE!"
                try:
                    bot.send_message(CHAT_ID, msg)
                except Exception as e:
                    print("Send message error:", e)

                last_price[name] = price
                last_sale[name] = on_sale

        time.sleep(60 * CHECK_EVERY_MINUTES)

if __name__ == "__main__":
    main()
