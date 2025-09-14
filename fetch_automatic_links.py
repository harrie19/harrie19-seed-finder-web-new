#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE_URL     = "https://www.zamnesia.com"
CATEGORY_URL = BASE_URL + "/de/35-hanfsamen/294-autoflowering-hanfsamen"
HEADERS      = {"User-Agent": "Mozilla/5.0"}

def get_html(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.text

def main():
    # 1) Einmal alle Produkte auf eine Seite holen
    url  = CATEGORY_URL + "?n=120"
    html = get_html(url)
    soup = BeautifulSoup(html, "html.parser")

    # 2) Links aus allen gängigen PrestaShop-Containern sammeln
    sel = "div.ajax_block_product a.product-name, .product_list a.product-name, .product-item a.product-name"
    items = set()
    for a in soup.select(sel):
        href = a.get("href")
        name = a.get_text(strip=True)
        if not href or not name:
            continue
        full = href if href.startswith("http") else urljoin(BASE_URL, href)
        items.add((name, full))

    # 3) In seeds.json schreiben
    seeds = [{"name": n, "link": l} for n, l in sorted(items)]
    with open("seeds.json", "w", encoding="utf-8") as f:
        json.dump(seeds, f, ensure_ascii=False, indent=2)

    print(f"→ {len(seeds)} Automatics gefunden und in seeds.json gespeichert.")
    
if __name__ == "__main__":
    main()
