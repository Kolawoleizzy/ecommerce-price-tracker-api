import os
import re
import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from . import models

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    )
}


async def fetch_product_details(url: str) -> dict:
    """Scrapes product title, numeric price, and stock availability."""
    async with httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Selectors tailored for books.toscrape.com (easily adaptable to Shopify/WooCommerce)
    title_el = soup.select_one("div.product_main h1") or soup.find("h1")
    price_el = soup.select_one("p.price_color")
    stock_el = soup.select_one("p.instock.availability")

    name = title_el.get_text(strip=True) if title_el else "Unknown Product"

    raw_price = price_el.get_text(strip=True) if price_el else "0.0"
    numeric_match = re.search(r"[\d,.]+", raw_price)
    price = float(numeric_match.group().replace(",", "")) if numeric_match else 0.0

    stock_text = stock_el.get_text(strip=True).lower() if stock_el else ""
    in_stock = "in stock" in stock_text

    return {"name": name, "price": price, "in_stock": in_stock}


async def trigger_webhook_alert(product: models.TrackedProduct, current_price: float):
    """Sends a JSON payload to n8n / Make when a price drops below target."""
    webhook_url = os.getenv("WEBHOOK_URL")
    if not webhook_url:
        return

    payload = {
        "event": "PRICE_DROP_ALERT",
        "product_id": product.id,
        "product_name": product.name,
        "url": product.url,
        "target_price": product.target_price,
        "current_price": current_price,
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            await client.post(webhook_url, json=payload)
        except httpx.HTTPError:
            pass  # Log in production without crashing the scrape cycle


async def run_scrape_for_product(db: Session, product: models.TrackedProduct):
    """Executes scrape, saves snapshot, and checks alert rules."""
    data = await fetch_product_details(product.url)

    if not product.name or product.name == "Unknown Product":
        product.name = data["name"]

    record = models.PriceHistory(
        product_id=product.id,
        price=data["price"],
        in_stock=data["in_stock"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    if data["in_stock"] and data["price"] <= product.target_price:
        await trigger_webhook_alert(product, data["price"])

    return record