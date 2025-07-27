import uuid
import asyncio
import re
import traceback
import os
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

async def scrape_product(url):
    print(f"[DEBUG] Scraping başlıyor: {url}")
    
    # Marka tespiti
    brand = "Bilinmiyor"
    try:
        for domain, brand_name in BRANDS:
            if domain in url:
                brand = brand_name
                break
    except:
        pass
    
    try:
        async with async_playwright() as p:
            # Browser'ı başlat - Free tier için optimize edilmiş
            browser = await p.webkit.launch(
                headless=True,  # Free tier'da headless zorunlu
                args=[
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-gpu',
                    '--disable-images',  # Görsel yükleme kapalı (memory tasarrufu)
                    '--disable-javascript',  # JS kapalı (hız için)
                    '--disable-plugins',
                    '--disable-extensions',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding',
                    '--disable-features=TranslateUI',
                    '--disable-ipc-flooding-protection',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor',
                    '--memory-pressure-off',
                    '--max_old_space_size=256',  # Memory limiti düşük
                    '--single-process',  # Tek process (memory tasarrufu)
                    '--no-zygote',
                    '--disable-setuid-sandbox',
                ]
            )
            
            try:
                # Context oluştur - Minimal ayarlar
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    viewport={'width': 1280, 'height': 720},  # Daha küçük viewport
                    extra_http_headers={
                        'Accept-Language': 'tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7',
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                        'Referer': 'https://www.google.com/',
                        'Connection': 'keep-alive',
                        'Upgrade-Insecure-Requests': '1',
                    }
                )
                
                # Sayfa oluştur
                page = await context.new_page()
                
                # Ürün sayfasına git - Daha kısa timeout
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                await page.wait_for_timeout(1000)  # Daha kısa bekleme
                
                # Başlık çek - Basitleştirilmiş
                title = None
                try:
                    title_element = await page.query_selector('h1') or await page.query_selector('title')
                    if title_element:
                        title = await title_element.text_content()
                    
                    if title and title.strip():
                        title = title.strip().upper()
                        title = re.sub(r'[^\w\s\-\.]', '', title)
                        title = re.sub(r'\s+', ' ', title).strip()
                    else:
                        title = "Başlık bulunamadı"
                        
                except Exception as e:
                    print(f"[HATA] Başlık çekilemedi: {e}")
                    title = "Başlık bulunamadı"

                # Görsel çek - Basitleştirilmiş
                image = None
                try:
                    img_element = await page.query_selector('img[src*=".jpg"], img[src*=".jpeg"], img[src*=".webp"], img[src*=".png"]')
                    if img_element:
                        image = await img_element.get_attribute('src')
                            
                except Exception as e:
                    print(f"[HATA] Görsel çekilemedi: {e}")
                    image = None

                # Fiyat çek - Basitleştirilmiş
                price = None
                try:
                    page_text = await page.text_content()
                    price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                    match = price_pattern.search(page_text)
                    if match:
                        price = match.group(1)
                    else:
                        price = "Fiyat bulunamadı"
                            
                except Exception as e:
                    print(f"[HATA] Fiyat çekilemedi: {e}")
                    price = "Fiyat bulunamadı"

                print(f"[DEBUG] Çekilen başlık: {title}")
                print(f"[DEBUG] Çekilen fiyat: {price}")
                print(f"[DEBUG] Çekilen marka: {brand}")
                
                return {
                    "id": str(uuid.uuid4()),
                    "url": url,
                    "name": title.strip() if title else "İsim bulunamadı",
                    "price": price,
                    "image": image,
                    "brand": brand,
                    "sizes": []
                }
                
            finally:
                await browser.close()
                
    except Exception as e:
        print(f"[HATA] Scraping başarısız: {e}")
        traceback.print_exc()
        return {
            "id": str(uuid.uuid4()),
            "url": url,
            "name": "Scraping hatası",
            "price": "Fiyat bulunamadı",
            "image": None,
            "brand": brand,
            "sizes": []
        }

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        product_url = request.form.get("product_url")
        if product_url:
            try:
                # Async fonksiyonu çalıştır - Timeout ile
                product = asyncio.wait_for(scrape_product(product_url), timeout=30)
                if product:
                    products.append(product)
            except asyncio.TimeoutError:
                print("[HATA] Scraping timeout - Free tier limiti")
                products.append({
                    "id": str(uuid.uuid4()),
                    "url": product_url,
                    "name": "Timeout - Ücretsiz plan limiti",
                    "price": "Fiyat bulunamadı",
                    "image": None,
                    "brand": "Bilinmiyor",
                    "sizes": []
                })
            except Exception as e:
                print(f"[HATA] Ürün eklenirken hata: {e}")
                traceback.print_exc()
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

# Free tier için health check
@app.route("/health")
def health():
    return {"status": "ok", "products_count": len(products)}

if __name__ == "__main__":
    # Render için port ayarı
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)