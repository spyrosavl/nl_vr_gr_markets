"""Fetch market data from external sources and save as normalized parquet files.

Each row represents a price for a specific product in a specific supermarket.
"""

import json
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

# Data sources
GR_PRICES_URL = "https://warply.s3.amazonaws.com/applications/ed840ad545884deeb6c6b699176797ed/basket-retailers/prices.json"
NL_SUPERMARKETS_URL = "https://raw.githubusercontent.com/supermarkt/checkjebon/refs/heads/main/data/supermarkets.json"

# Output paths
DATA_DIR = Path(__file__).parent / "data"
GR_PRICES_FILE = DATA_DIR / "gr_prices.parquet"
NL_PRICES_FILE = DATA_DIR / "nl_prices.parquet"


def fetch_json(url: str) -> dict | list:
    """Fetch JSON data from a URL."""
    with urlopen(url) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_gr_prices() -> pd.DataFrame:
    """Fetch and normalize Greek market prices data.

    Returns a DataFrame where each row is a product-supermarket-price combination.
    """
    print(f"Fetching Greek prices from {GR_PRICES_URL}...")
    data = fetch_json(GR_PRICES_URL)

    result = data["context"]["MAPP_PRODUCTS"]["result"]

    # Build merchant lookup
    merchants = {m["merchant_uuid"]: m for m in result["merchants"]}

    # Build supplier lookup
    suppliers = {s["id"]: s["name"] for s in result["suppliers"]}

    # Normalize products: one row per product-merchant-price
    rows = []
    for product in result["products"]:
        # Parse extra fields
        extra = json.loads(product.get("extra_fields", "{}"))

        for price_entry in product.get("prices", []):
            merchant_id = int(price_entry["merchant_uuid"])
            merchant = merchants.get(merchant_id, {})

            rows.append(
                {
                    "product_name": product["name"],
                    "barcode": product["barcode"],
                    "supermarket_id": merchant_id,
                    "supermarket_name": merchant.get("display_name", merchant.get("name")),
                    "price": price_entry["price"],
                    "price_normalized": price_entry.get("price_normalized"),
                    "unit": extra.get("unit"),
                    "date": extra.get("date"),
                    "supplier": suppliers.get(product.get("supplier")),
                    "promo": product.get("promo", False),
                    "country": "GR",
                }
            )

    df = pd.DataFrame(rows)
    print(f"  Fetched {len(df)} product-supermarket prices")
    return df


def fetch_nl_prices() -> pd.DataFrame:
    """Fetch and normalize Dutch supermarket prices data.

    Returns a DataFrame where each row is a product-supermarket-price combination.
    """
    print(f"Fetching Dutch prices from {NL_SUPERMARKETS_URL}...")
    data = fetch_json(NL_SUPERMARKETS_URL)

    # Supermarket name mapping
    supermarket_names = {
        "ah": "Albert Heijn",
        "aldi": "Aldi",
        "boni": "Boni",
        "coop": "Coop",
        "dekamarkt": "DekaMarkt",
        "dirk": "Dirk",
        "hoogvliet": "Hoogvliet",
        "jan-linders": "Jan Linders",
        "jumbo": "Jumbo",
        "lidl": "Lidl",
        "nettorama": "Nettorama",
        "plus": "Plus",
        "vomar": "Vomar",
    }

    # Normalize: one row per product-supermarket-price
    rows = []
    for supermarket in data:
        supermarket_id = supermarket["n"]
        supermarket_name = supermarket_names.get(supermarket_id, supermarket_id)

        for product in supermarket.get("d", []):
            rows.append(
                {
                    "product_name": product["n"],
                    "product_url": product.get("l"),
                    "supermarket_id": supermarket_id,
                    "supermarket_name": supermarket_name,
                    "price": product["p"],
                    "size": product.get("s"),
                    "country": "NL",
                }
            )

    df = pd.DataFrame(rows)
    print(f"  Fetched {len(df)} product-supermarket prices")
    return df


def main() -> None:
    """Fetch all data and save to parquet files."""
    DATA_DIR.mkdir(exist_ok=True)

    # Fetch and save Greek prices
    gr_prices = fetch_gr_prices()
    gr_prices.to_parquet(GR_PRICES_FILE, index=False)
    print(f"  Saved to {GR_PRICES_FILE}")

    # Fetch and save Dutch prices
    nl_prices = fetch_nl_prices()
    nl_prices.to_parquet(NL_PRICES_FILE, index=False)
    print(f"  Saved to {NL_PRICES_FILE}")

    print("\nDone!")


if __name__ == "__main__":
    main()
