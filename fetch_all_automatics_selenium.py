#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json, re, time, requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from urllib.parse import urljoin
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL     = "https://www.zamnesia.com"
CATEGORY_URL = BASE_URL + "/de/35-hanfsamen/294-autoflowering-hanfsamen"
HEADERS      = {"User-Agent": "Mozilla/5.0"}
RE_1_SEED    = re.compile(r"Anzahl der Samen:\s*1\s*([\d\.,]+)\s*€", re.IGNORECASE)

def format_eur(num_str):
    s = num_str.strip().replace(',', '.')
    if s.count('.') > 1:
        parts = s.split('.')
        s = ''.join(parts[:-1]) + '.' + parts[-1]
    return f"{float(s):.2f}".replace('.', ',') + " €"

def fetch_unit_price(url):
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    html = resp.text
    # A) Klartext-Preis
    m = RE_1_SEED.search(html)
    if m:
        return format_eur(m.group(1))
    # B) JSON-LD Fallback
    soup = BeautifulSoup(html, "html.parser")
    for sc in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(sc.string or "{}")
        except:
            continue
        items = data if isinstance(data, list) else [data]
        for e in items:
            if isinstance(e, dict) and e.get("@type") == "Product":
                offers = e.get("offers", {})
                if isinstance(offers, dict) and "price" in offers:
                    return format_eur(str(offers["price"]))
                if isinstance(offers, list):
                    for o in offers:
                        if isinstance(o, dict) and "price" in o:
                            return format_eur(str(o["price"]))
    # C) Sichtbarer-Preis-Fallback
    el = soup.select_one("[itemprop='price'], .product-price__current, span.price, .price")
    if el:
        t = el.get_text(strip=True)
        mm = re.search(r"([\d\.,]+)\s*€", t)
        if mm:
            return format_eur(mm.group(1))
    return "–"

def main():
    # 1) Headless Chrome starten
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    # 2) Kategorie laden + scrollen
    driver.get(CATEGORY_URL)
    time.sleep(3)
    last_h = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        new_h = driver.execute_script("return document.body.scrollHeight")
        if new_h == last_h:
            break
        last_h = new_h

    # 3) Echte Produkt-Links abfragen
    elems = driver.find_elements(
        By.CSS_SELECTOR,
        "div.ajax_block_product a[href*='/de/'][href$='.html']"
    )
    seen = set()
    products = []
    for e in elems:
        href = e.get_attribute("href")
        name = e.get_attribute("title") or e.text.strip()
        if not href or not name or href in seen:
            continue
        seen.add(href)
        products.append((name, href))
    driver.quit()

    print(f"→ {len(products)} Automatics gefunden. Preise werden ermittelt…")

    # 4) Preise holen + JSON schreiben
    results = []
    for name, link in products:
        price = fetch_unit_price(link)
        print(f"{name}: {price}")
        results.append({"name": name, "link": link, "unit_price": price})

    with open("seeds.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"→ seeds.json erfolgreich aktualisiert ({len(results)} Einträge).")

if __name__ == "__main__":
    main()
