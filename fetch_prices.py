#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import re
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

PRICE_RE_1_SEED = re.compile(r"Anzahl der Samen:\s*1\s*([\d\.,]+)\s*€", re.IGNORECASE)

def format_eur(num_str):
    # Entfernt nur Tausenderpunkte, nicht den Dezimalpunkt
    cleaned = num_str.strip()
    # Erst Komma in Punkt umwandeln
    cleaned = cleaned.replace(',', '.')
    # Falls es mehr als einen Punkt gibt, entferne alle bis auf den letzten (Tausenderpunkte)
    if cleaned.count('.') > 1:
        parts = cleaned.split('.')
        cleaned = ''.join(parts[:-1]) + '.' + parts[-1]
    val = float(cleaned)
    return f"{val:.2f}".replace('.', ',') + " €"

def fetch_unit_price(url):
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    html = resp.text
    soup = BeautifulSoup(html, "html.parser")

    # 1) Suche gezielt nach "Anzahl der Samen: 1 <Preis> €"
    m = PRICE_RE_1_SEED.search(html)
    if m:
        return format_eur(m.group(1))

    # 2) JSON-LD: @type Product → offers.price
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        for entry in items:
            if isinstance(entry, dict) and entry.get("@type") == "Product":
                offers = entry.get("offers")
                if isinstance(offers, dict) and "price" in offers:
                    return format_eur(str(offers["price"]))
                if isinstance(offers, list):
                    for off in offers:
                        if isinstance(off, dict) and "price" in off:
                            return format_eur(str(off["price"]))

    # 3) Sichtbarer Preis-Node als Fallback
    el = soup.select_one("span.product-price__current, .product-price__current, .price, [itemprop='price']")
    if el:
        txt = el.get_text(strip=True)
        m2 = re.search(r"([\d\.,]+)\s*€", txt)
        if m2:
            return format_eur(m2.group(1))

    raise RuntimeError("Einzelpreis nicht gefunden")

def main():
    with open("seeds.json", encoding="utf-8") as f:
        seeds = json.load(f)

    for item in seeds:
        try:
            up = fetch_unit_price(item["link"])
            item["unit_price"] = up
            print(f"{item['name']}: {up}")
        except Exception as e:
            print(f"Fehler bei {item['name']}: {e}")

    with open("seeds.json", "w", encoding="utf-8") as f:
        json.dump(seeds, f, ensure_ascii=False, indent=2)
    print("→ seeds.json erfolgreich aktualisiert.")

if __name__ == "__main__":
    main()
