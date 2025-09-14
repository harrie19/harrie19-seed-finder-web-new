#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import re
import time
from urllib.parse import urljoin, urlparse, urlunparse, parse_qs, urlencode

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.zamnesia.com"
CATEGORY_URL = "https://www.zamnesia.com/de/35-hanfsamen/294-autoflowering-hanfsamen"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
}

# 1-Samen-Preis in freiem Text (z.B. 'Anzahl der Samen: 1 8,54 €')
RE_1_SEED = re.compile(r"Anzahl der Samen:\s*1\s*([\d\.,]+)\s*€", re.IGNORECASE)

def http_get(url, params=None):
    # kleine Retry-Logik
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=HEADERS, params=params, timeout=30)
            resp.raise_for_status()
            return resp
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1.2)
    raise RuntimeError("Unreachable")

def format_eur(num_str):
    s = num_str.strip().replace(',', '.')
    if s.count('.') > 1:
        parts = s.split('.')
        s = ''.join(parts[:-1]) + '.' + parts[-1]
    val = float(s)
    return f"{val:.2f}".replace('.', ',') + " €"

def extract_links_from_page(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    # Links aus klassischer Produktliste
    for a in soup.select(".product_list a.product-name, .product-item a.product-name, a.product-name"):
        href = a.get("href")
        if not href:
            continue
        full = href if href.startswith("http") else urljoin(base_url, href)
        links.add(full)
    return links

def find_pagination_targets(html, current_url):
    soup = BeautifulSoup(html, "html.parser")
    pages = set()

    # rel="next"
    nxt = soup.select_one("a[rel='next']")
    if nxt and nxt.get("href"):
        pages.add(urljoin(current_url, nxt["href"]))

    # Paginierung über Seitenzahlen (z.B. ul.pagination a)
    for a in soup.select("ul.pagination a, .pagination a, .paginacja a"):
        href = a.get("href")
        if href:
            pages.add(urljoin(current_url, href))

    # Sicherheitsnetz: p=2,3,... generieren, wenn wir eine aktuelle p erkennen
    parsed = urlparse(current_url)
    qs = parse_qs(parsed.query)
    if "p" in qs:
        try:
            p_now = int(qs["p"][0])
            for p in range(p_now + 1, p_now + 6):
                new_qs = qs.copy()
                new_qs["p"] = [str(p)]
                new_query = urlencode({k: v[0] for k, v in new_qs.items()})
                pages.add(urlunparse(parsed._replace(query=new_query)))
        except Exception:
            pass

    return pages

def extract_product_name(html):
    soup = BeautifulSoup(html, "html.parser")
    # JSON-LD Product name
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        for entry in items:
            if isinstance(entry, dict) and entry.get("@type") == "Product" and entry.get("name"):
                return entry["name"].strip()
    # H1 Fallback
    h1 = soup.find("h1")
    if h1 and h1.get_text(strip=True):
        return h1.get_text(strip=True)
    # title Fallback
    if soup.title and soup.title.get_text(strip=True):
        return soup.title.get_text(strip=True)
    return ""

def fetch_unit_price(product_url):
    html = http_get(product_url).text

    # A) Klartext "Anzahl der Samen: 1 … €"
    m = RE_1_SEED.search(html)
    if m:
        return format_eur(m.group(1))

    # B) JSON-LD offers.price
    soup = BeautifulSoup(html, "html.parser")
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

    # C) Sichtbarer Preis-Knoten als Fallback
    el = soup.select_one("span.product-price__current, .product-price__current, .price, [itemprop='price']")
    if el:
        txt = el.get_text(strip=True)
        m2 = re.search(r"([\d\.,]+)\s*€", txt)
        if m2:
            return format_eur(m2.group(1))

    # Kein Preis gefunden
    return "–"

def crawl_category(start_url):
    to_visit = {start_url}
    visited = set()
    product_links = set()

    while to_visit:
        url = to_visit.pop()
        if url in visited:
            continue
        visited.add(url)
        resp = http_get(url)
        html = resp.text

        # Produktlinks einsammeln
        found = extract_links_from_page(html, BASE_URL)
        product_links.update(found)

        # Pagination-Ziele hinzufügen
        for next_url in find_pagination_targets(html, url):
            if next_url not in visited and next_url not in to_visit:
                to_visit.add(next_url)

    return sorted(product_links)

def main():
    print("→ Kategorie wird gecrawlt…")
    product_urls = crawl_category(CATEGORY_URL)
    print(f"→ {len(product_urls)} Produktlinks gefunden. Preise werden ermittelt…")

    # Deduplizierung nach Link
    seen = set()
    results = []

    for link in product_urls:
        if link in seen:
            continue
        seen.add(link)
        try:
            product_html = http_get(link).text
            name = extract_product_name(product_html) or link.rsplit("/",1)[-1].replace("-", " ").replace(".html", "")
            unit_price = fetch_unit_price(link)
            results.append({"name": name, "link": link, "unit_price": unit_price})
            print(f"{name}: {unit_price}")
        except Exception as e:
            print(f"Fehler bei {link}: {e}")
            results.append({"name": "", "link": link, "unit_price": "–"})

    with open("seeds.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"→ seeds.json aktualisiert ({len(results)} Einträge).")

if __name__ == "__main__":
    main()
