#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json, re, time, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE_URL = "https://www.zamnesia.com"
CAT_URL  = BASE_URL + "/de/35-hanfsamen/294-autoflowering-hanfsamen?n=120"
HEADERS  = { "User-Agent": "Mozilla/5.0" }
RE_PRICE = re.compile(r"Anzahl der Samen:\s*1\s*([\d\.,]+)\s*€", re.IGNORECASE)

def format_price(s):
    x = s.strip().replace(',', '.')
    if x.count('.') > 1:
        parts = x.split('.')
        x = ''.join(parts[:-1]) + '.' + parts[-1]
    return f"{float(x):.2f}".replace('.', ',') + " €"

def get_html(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.text

def parse_price(html):
    m = RE_PRICE.search(html)
    if m:
        return format_price(m.group(1))
    soup = BeautifulSoup(html, "html.parser")
    for sc in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(sc.string or "")
        except:
            continue
        items = data if isinstance(data, list) else [data]
        for obj in items:
            if obj.get("@type") == "Product":
                offers = obj.get("offers", {})
                if isinstance(offers, dict) and "price" in offers:
                    return format_price(str(offers["price"]))
    node = soup.select_one("[itemprop='price'], .price, span.price")
    if node:
        mm = re.search(r"([\d\.,]+)\s*€", node.get_text(strip=True))
        if mm:
            return format_price(mm.group(1))
    return "–"

def extract_specs(html):
    soup = BeautifulSoup(html, "html.parser")
    specs = { "thc_content": None, "yield": None, "growth_time": None }

    # 1) dt/dd-Liste
    for dt in soup.select("dt"):
        label = dt.get_text(strip=True)
        dd    = dt.find_next_sibling("dd")
        if not dd:
            continue
        val = dd.get_text(strip=True)

        if "THC" in label:
            nums = re.findall(r"([\d\.,]+)", val)
            if nums:
                specs["thc_content"] = float(nums[-1].replace(',', '.'))

        if "Ertrag" in label:
            specs["yield"] = val

        if ("Blütezeit" in label or "Wachstumsdauer" in label) and specs["growth_time"] is None:
            # Wochen-Bereich: z.B. "7 – 8 Wochen"
            mw = re.search(r"(\d+)(?:\D+\d+)?\s*Wochen", val, re.IGNORECASE)
            if mw:
                specs["growth_time"] = int(mw.group(1)) * 7
            else:
                md = re.search(r"(\d+)(?:\D+\d+)?\s*Tage", val, re.IGNORECASE)
                if md:
                    specs["growth_time"] = int(md.group(1))

    # 2) Tabellen-Fallback
    for tr in soup.select("table tr"):
        cols = tr.find_all(["th","td"])
        if len(cols) != 2:
            continue
        label = cols[0].get_text(strip=True)
        val   = cols[1].get_text(strip=True)

        if "THC" in label and specs["thc_content"] is None:
            nums = re.findall(r"([\d\.,]+)", val)
            if nums:
                specs["thc_content"] = float(nums[-1].replace(',', '.'))

        if "Ertrag" in label and specs["yield"] is None:
            specs["yield"] = val

        if ("Blütezeit" in label or "Wachstumsdauer" in label) and specs["growth_time"] is None:
            mw = re.search(r"(\d+)(?:\D+\d+)?\s*Wochen", val, re.IGNORECASE)
            if mw:
                specs["growth_time"] = int(mw.group(1)) * 7
            else:
                md = re.search(r"(\d+)(?:\D+\d+)?\s*Tage", val, re.IGNORECASE)
                if md:
                    specs["growth_time"] = int(md.group(1))

    # 3) Globaler Fallback im Roh-HTML
    if specs["growth_time"] is None:
        m = re.search(r"(\d+)(?:\D+\d+)?\s*Wochen", html, re.IGNORECASE)
        if m:
            specs["growth_time"] = int(m.group(1)) * 7
        else:
            m2 = re.search(r"(\d+)(?:\D+\d+)?\s*Tage", html, re.IGNORECASE)
            if m2:
                specs["growth_time"] = int(m2.group(1))

    return specs

def main():
    print("→ Crawle Kategorie…")
    cat_html = get_html(CAT_URL)
    cat_soup = BeautifulSoup(cat_html, "html.parser")
    elems    = cat_soup.select("div.ajax_block_product a[href*='/de/'][href$='.html']")
    seen, prods = set(), []
    for a in elems:
        url   = urljoin(BASE_URL, a["href"])
        title = a.get("title") or a.get_text(strip=True)
        if url in seen:
            continue
        seen.add(url)
        prods.append((title, url))

    print(f"→ {len(prods)} Automatics gefunden. Sammle Preise & Specs…")
    out = []
    for name, link in prods:
        print(f"   {name}")
        html  = get_html(link)
        price = parse_price(html)
        sp    = extract_specs(html)
        out.append({
            "name":         name,
            "link":         link,
            "unit_price":   price,
            "thc_content":  sp["thc_content"],
            "yield":        sp["yield"],
            "growth_time":  sp["growth_time"]
        })
        time.sleep(0.5)

    with open("seeds.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("→ seeds.json aktualisiert.")
    
if __name__ == "__main__":
    main()
