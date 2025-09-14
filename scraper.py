from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import json, re

def scrape():
    category_url = "https://www.zamnesia.com/de/35-hanfsamen/368-zamnesia-seeds"
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(category_url, wait_until="domcontentloaded")
        page.wait_for_selector("div.ajax_block_product", timeout=30000)
        soup = BeautifulSoup(page.content(), "html.parser")
        products = soup.select("div.ajax_block_product")[:12]

        for p in products:
            # Name & Link
            a = p.select_one("a.product_img_link")
            name = a.get("title") or a.get_text(strip=True) or "Unbekannt"
            href = a.get("href") or ""
            if href and not href.startswith("http"):
                href = "https://www.zamnesia.com" + href

            price = thc = bluete = ertrag = "-"

            # Detailseite öffnen
            dp = browser.new_page(viewport={'width':800,'height':600})
            dp.goto(href, wait_until="networkidle")

            # Auf 1 Samen-Variante klicken
            try:
                selector = 'li[data-product-quantity="1"]'
                dp.wait_for_selector(selector, timeout=5000)
                dp.click(selector)
                dp.wait_for_timeout(300)
            except:
                pass

            # Preis auslesen
            try:
                txt = dp.query_selector("span.current-price, span.price").inner_text().strip()
                num = re.search(r'([\d\.,]+)', txt).group(1)
                num = num.replace('.', '').replace(',', '.')
                price = f"{float(num):.2f} €"
            except:
                price = "-"

            # Weitere Infos mit BeautifulSoup
            dsoup = BeautifulSoup(dp.content(), "html.parser")
            for li in dsoup.select("li"):
                t = li.get_text(strip=True)
                if "THC" in t    and thc    == "-": thc    = t
                if "Blütezeit" in t and bluete == "-": bluete = t
                if "Ertrag" in t  and ertrag == "-": ertrag = t

            dp.close()
            results.append({
                "name":   name,
                "price":  price,
                "thc":    thc,
                "bluete": bluete,
                "ertrag": ertrag,
                "link":   href
            })
            print(f"✓ {name}: {price}")

        browser.close()

    with open("seeds.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("✔ Done — seeds.json ist aktuell.")

if __name__ == "__main__":
    scrape()
