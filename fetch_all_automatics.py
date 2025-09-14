#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json, re, time, requests

BASE_URL = "https://www.zamnesia.com"
CAT_PATH = "/de/35-hanfsamen/294-autoflowering-hanfsamen"
HEADERS  = {
    "User-Agent":      "Mozilla/5.0",
    "Accept":          "application/json,text/html",
    "Accept-Language": "de-DE,de;q=0.9"
}

# Markdown-Link: [Title](https://…de/...html)
LINK_RE = re.compile(
    r"

\[(?!\!)(?P<title>[^\]

]+?)\]

\("
    r"(?P<link>https://www\\.zamnesia\\.com/de/[^)]+?\\.html)\)",
    re.IGNORECASE
)

# Exakter 1-Samen-Preis im Klartext
RE_1_SEED = re.compile(r"Anzahl der Samen:\s*1\s*([\d\.,]+)\s*€", re.IGNORECASE)

def format_eur(num_str):
    s = num_str.strip().replace(",", ".")
    if s.count(".") > 1:
        parts = s.split(".")
        s = "".join(parts[:-1]) + "." + parts[-1]
    return f"{float(s):.2f}".replace(".", ",") + " €"

def fetch_unit_price(session, url):
    r = session.get(url, headers={"User-Agent": HEADERS["User-Agent"]}, timeout=30)
    r.raise_for_status()
    html = r.text

    m = RE_1_SEED.search(html)
    if m:
        return format_eur(m.group(1))

    # JSON-LD-Fallback
    from bs4 import BeautifulSoup
    try:
        soup = BeautifulSoup(html, "html.parser")
        for sc in soup.find_all("script", type="application/ld+json"):
            data = json.loads(sc.string or "{}")
            items = data if isinstance(data, list) else [data]
            for e in items:
                if e.get("@type") == "Product":
                    offers = e.get("offers", {})
                    if isinstance(offers, dict) and "price" in offers:
                        return format_eur(str(offers["price"]))
    except Exception:
        pass

    # Sichtbarer Preis
    try:
        el = soup.select_one("[itemprop='price'], .product-price__current, span.price")
        txt = el.get_text(strip=True)
        m2 = re.search(r"([\d\.,]+)\s*€", txt)
        if m2:
            return format_eur(m2.group(1))
    except Exception:
        pass

    return "–"

def fetch_page_content(session, page):
    params = {"n": "120"}
    if page > 1:
        params["p"] = str(page)
    r = session.get(BASE_URL + CAT_PATH, params=params, timeout=30)
    r.raise_for_status()
    try:
        return r.json()["objects"][0]["content"]
    except ValueError:
        return r.text

def crawl_category():
    session = requests.Session()
    session.headers.update(HEADERS)

    seen_links = set()
    results = []
    page = 1

    while True:
        content = fetch_page_content(session, page)
        matches = LINK_RE.finditer(content)

        new_count = 0
        for m in matches:
            link  = m.group("link")
            title = m.group("title").strip()
            if link not in seen_links:
                seen_links.add(link)
                results.append((title, link))
                new_count += 1

        if new_count == 0:
            break

        print(f"Seite {page}: {new_count} neue Links")
        page += 1
        time.sleep(1)

    return results, session

def main():
    print("→ Kategorie wird gecrawlt…")
    products, session = crawl_category()
    print(f"→ {len(products)} Produktlinks gefunden. Preise werden ermittelt…")

    seeds = []
    for name, link in products:
        price = fetch_unit_price(session, link)
        print(f"{name}: {price}")
        seeds.append({"name": name, "link": link, "unit_price": price})

    with open("seeds.json", "w", encoding="utf-8") as f:
        json.dump(seeds, f, ensure_ascii=False, indent=2)

    print(f"→ seeds.json aktualisiert ({len(seeds)} Einträge).")

if __name__ == "__main__":
    main()
