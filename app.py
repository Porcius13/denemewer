import uuid
import asyncio
import re
from flask import Flask, render_template, request, redirect, url_for
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

app = Flask(__name__)
products = []

BRANDS = [
    ("koton.com", "Koton"),
    ("ltbjeans.com", "LTB Jeans"),
    ("colins.com.tr", "Colin's"),
    ("defacto.com.tr", "Defacto"),
    ("boyner.com.tr", "Boyner"),
    ("superstep.com.tr", "Superstep"),
    ("catiuniform.com", "Çatı Uniform"),
    ("oysho.com", "Oysho"),
    ("mango.com", "Mango"),
    ("zara.com", "Zara"),
    ("bershka.com", "Bershka"),
    ("stradivarius.com", "Stradivarius"),
    ("pullandbear.com", "Pull&Bear"),
    ("hm.com", "H&M"),
    ("lcwaikiki.com", "LC Waikiki"),
    ("trendyol.com", "Trendyol"),
    ("adidas.com.tr", "Adidas"),
    ("nike.com", "Nike"),
    ("penti.com", "Penti"),
    ("mavi.com", "Mavi"),
]

SITE_SELECTORS = {
    "koton.com": {
        "title": ['h1.product-title', 'h1'],
        "price": ['span.price', 'span.current-price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "ltbjeans.com": {
        "title": ['h1.product-title', 'h1'],
        "price": ['span.price', 'span.product-price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "colins.com.tr": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "defacto.com.tr": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "boyner.com.tr": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "superstep.com.tr": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "catiuniform.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "oysho.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "mango.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "zara.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "bershka.com": {
        "title": [
            'h1[data-testid="product-detail-name"]',
            'h1[data-qa="product-name"]',
            'h1[data-qa="product-title"]',
            'h1[data-test="product-title"]',
            'h1', '[class*="product-title"]'
        ],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-media', 'img[src*="product"]', 'img'],
    },
    "stradivarius.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "pullandbear.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.produc
        t-image', 'img[src*="product"]', 'img'],
    },
    "hm.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "lcwaikiki.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "trendyol.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "adidas.com.tr": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "nike.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "penti.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
    "mavi.com": {
        "title": ['h1', '[class*="product-title"]'],
        "price": ['span.price', '[class*="price"]'],
        "image": ['img.product-image', 'img[src*="product"]', 'img'],
    },
}

async def scrape_product(url):
    print(f"[DEBUG] Scraping başlıyor: {url}")
    browser = None
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.set_extra_http_headers({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/115.0.0.0 Safari/537.36",
                "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Referer": url,
                "Connection": "keep-alive",
            })
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(2000)
            except Exception as e:
                print(f"[HATA] Sayfa yüklenemedi: {url} - {e}")

            # Siteye göre selector seç
            site = next((s for s in SITE_SELECTORS if s in url), None)
            selectors = SITE_SELECTORS.get(site, {})

            # Başlık
            title = None
            try:
                for sel in selectors.get("title", []) + [
                    'h1[data-testid="product-detail-name"]',
                    'h1[data-qa="product-name"]',
                    'h1[data-qa="product-title"]',
                    'h1[data-test="product-title"]',
                    'h1', '[class*="title"]', '[class*="name"]'
                ]:
                    t = await page.locator(sel).first.text_content()
                    if t and len(t.strip()) > 2:
                        title = t.strip()
                        break
                if not title:
                    title = await page.title()
                if title:
                    title = title.upper()
            except Exception as e:
                print(f"[HATA] Başlık çekilemedi: {e}")
                title = "Başlık bulunamadı"

            # Görsel
            image = None
            try:
                # 1. Tüm img etiketlerinde src ve srcset kontrolü (.jpg, .jpeg, .webp, .png)
                img_elements = await page.locator('img').all()
                for img_elem in img_elements:
                    try:
                        src = await img_elem.get_attribute('src')
                        srcset = await img_elem.get_attribute('srcset')
                        candidates = []
                        if src:
                            candidates.append(src)
                        if srcset:
                            candidates += [c.split()[0] for c in srcset.split(',')]
                        for candidate in candidates:
                            if any(ext in candidate for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                image = candidate
                                break
                        if image:
                            break
                    except Exception:
                        continue
                # 2. Hala bulamazsan, HTML'de regex ile ara
                if not image:
                    all_html = await page.content()
                    match = re.search(r'https?://[^\s"\']+\.(?:jpg|jpeg|webp|png)', all_html)
                    if match:
                        image = match.group(0)
            except Exception as e:
                print(f"[HATA] Görsel çekilemedi: {e}")
                image = None

            # Fiyat (sadece gerçek fiyat formatı)
            price = None
            try:
                found = False
                price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL|\$|€)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL|\$|€))')
                for sel in selectors.get("price", []) + [
                    '[data-testid*="price"]', 'span.price', '*[class*="price"]', '*[id*="price"]',
                    '[class*="amount"]', '[class*="value"]', '[class*="cost"]', '[class*="fiyat"]', '[class*="tl"]',
                    'span', 'div', 'p'
                ]:
                    elems = await page.locator(sel).all_text_contents()
                    for elem in elems:
                        match = price_pattern.search(elem)
                        if match:
                            price = match.group(1)
                            found = True
                            break
                    if found:
                        break
                if not price:
                    all_html = await page.content()
                    match = price_pattern.search(all_html)
                    if match:
                        price = match.group(1)
            except Exception as e:
                print(f"[HATA] Fiyat çekilemedi: {e}")
                price = None
            if not price:
                price = "Fiyat bulunamadı"

            # Marka
            brand = "Bilinmiyor"
            try:
                for domain, bname in BRANDS:
                    if domain in url:
                        brand = bname
                        break
            except Exception as e:
                print(f"[HATA] Marka çekilemedi: {e}")

            # Bedenler ve stok durumu
            sizes = []
            try:
                # 1. Klasik: <option> veya <select> ile
                option_elements = await page.locator('option').all()
                for opt in option_elements:
                    text = (await opt.text_content() or "").strip()
                    disabled = await opt.get_attribute('disabled')
                    if text and len(text) < 15 and not text.lower().startswith("seçiniz"):
                        sizes.append({
                            "size": text,
                            "stock": "Yok" if disabled is not None or "tükendi" in text.lower() else "Var"
                        })
                # 2. Alternatif: <button> veya <li> ile
                if not sizes:
                    size_buttons = await page.locator('[class*="size"], [data-size], button, li').all()
                    for btn in size_buttons:
                        text = (await btn.text_content() or "").strip()
                        disabled = await btn.get_attribute('disabled')
                        aria_disabled = await btn.get_attribute('aria-disabled')
                        if text and len(text) < 15 and not text.lower().startswith("seçiniz"):
                            stock = "Yok" if (disabled is not None or aria_disabled == "true" or "tükendi" in text.lower()) else "Var"
                            sizes.append({"size": text, "stock": stock})
            except Exception as e:
                print(f"[HATA] Beden/stock çekilemedi: {e}")

            print(f"[DEBUG] Scraping başarılı: {url}")
            return {
                "id": str(uuid.uuid4()),
                "url": url,
                "name": title.strip() if title else "İsim bulunamadı",
                "price": price,
                "image": image,
                "brand": brand,
                "sizes": sizes
            }
    except Exception as e:
        import traceback
        print(f"[HATA] Genel hata: {e}")
        traceback.print_exc()
        return None
    finally:
        if browser:
            await browser.close()

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        product_url = request.form.get("product_url")
        if product_url:
            product = asyncio.run(scrape_product(product_url))
            if product:
                products.append(product)
        return redirect(url_for("index"))
    return render_template("index.html", products=products)

@app.route("/delete/<id>", methods=["POST"])
def delete_product(id):
    global products
    products = [p for p in products if p.get("id") != id]
    return redirect(url_for("index"))

@app.errorhandler(405)
def method_not_allowed(e):
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)