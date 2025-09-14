#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# Kategorie-Seite mit Autoflowering-Samen
CATEGORY_URL = "https://www.zamnesia.com/de/seedshop/cannabis-samen/autoflowering-samen.html"
HEADERS = { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" }

def fetch_autos():
    resp = requests.get(CATEGORY_URL, headers=HEADERS)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    items = []
    seen  = set()

    # Finde alle <a>-Tags mit "auto" im Link und ".html" am Ende
    for a in soup.find_all("a", href=re.compile(r"/de/.+auto.+\\.html")):
        href = a.get("href").strip()
        name = a.get_text(strip=True)
        if not href or not name:
            continue
        full = href if href.startswith("http") else urljoin(CATEGORY_URL, href)
        if full in seen:
            continue
        seen.add(full)
        items.append({ "name": name, "link": full })

    return items

def main():
    autos = fetch_autos()
    print(f"→ Gefundene Sorten: {len(autos)}")
    for s in autos:
        print("   ", s["name"], "-", s["link"])
    with open("seeds.json", "w", encoding="utf-8") as f:
        json.dump(autos, f, ensure_ascii=False, indent=2)
    print("→ seeds.json wurde aktualisiert.")

if __name__ == "__main__":
    main()
