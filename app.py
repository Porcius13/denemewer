import uuid
import re
import asyncio
from playwright.async_api import async_playwright
from flask import Flask, render_template, request, redirect, url_for
import os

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

async def scrape_product(url):
    print(f"[DEBUG] Scraping başlıyor: {url}")
    
    # Marka tespiti
    brand = "Bilinmiyor"
    try:
        from urllib.parse import urlparse
        parsed_url = urlparse(url)
        domain = parsed_url.netloc.lower()
        for brand_domain, brand_name in BRANDS:
            if brand_domain in domain:
                brand = brand_name
                break
    except:
        pass
    
    async with async_playwright() as p:
        browser = None
        try:
            browser = await p.chromium.launch(headless=False)  # Debug için görünür
            page = await browser.new_page()
            
            # User agent ve header'lar
            await page.set_extra_http_headers({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
                "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Sec-Fetch-User": "?1",
                "Cache-Control": "max-age=0",
                "DNT": "1",
                "Referer": "https://www.google.com/"
            })
            
            # Önce ana sayfaya git
            try:
                base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
                await page.goto(base_url, wait_until="domcontentloaded", timeout=10000)
                await page.wait_for_timeout(2000)
            except:
                pass
            
            # Ürün sayfasına git
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(3000)
            
            # Başlık çekme
            title = None
            try:
                title_selectors = [
                    'h1[data-testid="product-detail-name"]',
                    'h1.product-name',
                    'h1',
                    '[data-testid="product-name"]',
                    '.product-name',
                    'title'
                ]
                
                for selector in title_selectors:
                    try:
                        await page.wait_for_selector(selector, timeout=5000)
                        title = await page.locator(selector).first.text_content()
                        if title and title.strip():
                            title = title.strip().upper()
                            break
                    except:
                        continue
                        
                if not title:
                    title = await page.title()
                    if title:
                        title = title.upper()
                    else:
                        title = "Başlık bulunamadı"
                        
            except Exception as e:
                print(f"[HATA] Başlık çekilemedi: {e}")
                title = "Başlık bulunamadı"

            # Görsel çekme
            image = None
            try:
                image_selectors = [
                    'img[data-testid="product-detail-image"]',
                    'img.image-viewer-image',
                    'img.product-gallery-image',
                    'img[loading="lazy"]',
                    'img[class*="product"]',
                    'img'
                ]
                
                for selector in image_selectors:
                    try:
                        await page.wait_for_selector(selector, timeout=5000)
                        img_element = await page.locator(selector).first
                        image = await img_element.get_attribute('src')
                        if image:
                            break
                    except:
                        continue
                        
                # Eğer src bulunamazsa, srcset'ten dene
                if not image:
                    try:
                        img_element = await page.locator('img').first
                        srcset = await img_element.get_attribute('srcset')
                        if srcset:
                            # srcset'ten ilk URL'yi al
                            image = srcset.split(',')[0].split(' ')[0]
                    except:
                        pass
                        
                # Regex fallback - sayfadaki tüm img tag'lerini tara
                if not image:
                    try:
                        page_content = await page.content()
                        img_pattern = r'<img[^>]+src=["\']([^"\']+\.(?:jpg|jpeg|webp|png)[^"\']*)["\'][^>]*>'
                        matches = re.findall(img_pattern, page_content, re.IGNORECASE)
                        if matches:
                            image = matches[0]
                            if image.startswith('//'):
                                image = 'https:' + image
                            elif image.startswith('/'):
                                image = f"{parsed_url.scheme}://{parsed_url.netloc}{image}"
                    except Exception as e:
                        print(f"[HATA] Görsel regex fallback başarısız: {e}")
                        
            except Exception as e:
                print(f"[HATA] Görsel çekilemedi: {e}")
                image = None

            # Fiyat çekme
            price = None
            try:
                price_selectors = [
                    'span[data-testid="product-price-amount"]',
                    'span.price',
                    '.product-sale',
                    '.product-price',
                    'span',
                    'div'
                ]
                
                for selector in price_selectors:
                    try:
                        await page.wait_for_selector(selector, timeout=5000)
                        price_elements = await page.locator(selector).all()
                        
                        for element in price_elements:
                            price_text = await element.text_content()
                            if price_text and ('₺' in price_text or 'TL' in price_text):
                                price = price_text.strip()
                                break
                        if price:
                            break
                    except:
                        continue
                        
                # Regex fallback
                if not price:
                    try:
                        page_content = await page.content()
                        price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                        match = price_pattern.search(page_content)
                        if match:
                            price = match.group(1)
                    except Exception as e:
                        print(f"[HATA] Fiyat regex fallback başarısız: {e}")
                        
                if not price:
                    price = "Fiyat bulunamadı"
                    
            except Exception as e:
                print(f"[HATA] Fiyat çekilemedi: {e}")
                price = "Fiyat bulunamadı"

            print(f"[DEBUG] Scraping başarılı: {url}")
            return {
                "id": str(uuid.uuid4()),
                "url": url,
                "name": title,
                "price": price,
                "image": image,
                "brand": brand,
                "sizes": []
            }
            
        except Exception as e:
            print(f"[HATA] Scraping başarısız: {url} - {e}")
            return {
                "id": str(uuid.uuid4()),
                "url": url,
                "name": "Erişim engellendi",
                "price": "Fiyat bulunamadı",
                "image": None,
                "brand": brand,
                "sizes": []
            }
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
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
