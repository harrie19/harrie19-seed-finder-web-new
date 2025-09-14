#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import re
import gzip
import io
import requests
import xml.etree.ElementTree as ET

SITEMAP_INDEX = "https://www.zamnesia.com/sitemap.xml"
HEADERS = {"User-Agent": "Mozilla/5.0"}

AUTO_RE = re.compile(r"/de/.*(auto|automatic|autoflower|autoflowering).*\.html$", re.IGNORECASE)

def fetch_content(url):
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    content = resp.content
    # Falls die URL eine echte .gz-Datei ist, selbst entpacken
    if url.endswith(".gz"):
        with gzip.GzipFile(fileobj=io.BytesIO(content)) as f:
            return f.read()
    return content

def get_urls_from_sitemap(url):
    data = fetch_content(url)
    root = ET.fromstring(data)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    return [el.text for el in root.findall(".//sm:loc", ns)]

def main():
    # 1) Index-Sitemap laden
    index_urls = get_urls_from_sitemap(SITEMAP_INDEX)

    # 2) Produkt-Sitemaps herausfiltern (können .xml oder .xml.gz sein)
    product_sitemaps = [u for u in index_urls if "product-sitemap" in u]

    seen = set()
    results = []

    # 3) Alle Produkt-Sitemaps durchgehen
    for sm in product_sitemaps:
        try:
            product_urls = get_urls_from_sitemap(sm)
        except Exception as e:
            print(f"Warnung: Konnte {sm} nicht lesen: {e}")
            continue
        for url in product_urls:
            if AUTO_RE.search(url):
                if url not in seen:
                    seen.add(url)
                    # Einfacher Name aus URL (bereinigt)
                    name = url.rstrip("/").split("/")[-1].replace("-", " ").replace(".html", "")
                    results.append({"name": name, "link": url})

    # 4) in seeds.json speichern
    with open("seeds.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"→ {len(results)} Autoflowering-Produklinks gespeichert (seeds.json).")

if __name__ == "__main__":
    main()
