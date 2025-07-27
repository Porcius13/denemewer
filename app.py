import uuid
import asyncio
import re
from flask import Flask, render_template, request, redirect, url_for
from playwright.async_api import async_playwright
from urllib.parse import urlparse

app = Flask(__name__)
app.config['DEBUG'] = False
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
    browser = None
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-accelerated-2d-canvas',
                    '--no-first-run',
                    '--no-zygote',
                    '--disable-gpu',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding',
                    '--disable-features=TranslateUI',
                    '--disable-ipc-flooding-protection',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor',
                ]
            )
            
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                extra_http_headers={
                    'Accept-Language': 'tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Cache-Control': 'no-cache',
                    'Pragma': 'no-cache',
                    'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
                    'Sec-Ch-Ua-Mobile': '?0',
                    'Sec-Ch-Ua-Platform': '"Windows"',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'none',
                    'Sec-Fetch-User': '?1',
                    'Upgrade-Insecure-Requests': '1',
                }
            )
            
            page = await context.new_page()
            
            # Daha güçlü bot korumasını atlat
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined,
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5],
                });
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['tr-TR', 'tr', 'en-US', 'en'],
                });
                Object.defineProperty(navigator, 'permissions', {
                    get: () => ({
                        query: async () => ({ state: 'granted' })
                    }),
                });
                Object.defineProperty(navigator, 'platform', {
                    get: () => 'Win32',
                });
                Object.defineProperty(navigator, 'hardwareConcurrency', {
                    get: () => 8,
                });
                Object.defineProperty(navigator, 'deviceMemory', {
                    get: () => 8,
                });
                Object.defineProperty(navigator, 'maxTouchPoints', {
                    get: () => 0,
                });
                Object.defineProperty(navigator, 'cookieEnabled', {
                    get: () => true,
                });
                Object.defineProperty(navigator, 'doNotTrack', {
                    get: () => null,
                });
                Object.defineProperty(navigator, 'onLine', {
                    get: () => true,
                });
                Object.defineProperty(navigator, 'productSub', {
                    get: () => '20030107',
                });
                Object.defineProperty(navigator, 'vendor', {
                    get: () => 'Google Inc.',
                });
                Object.defineProperty(navigator, 'vendorSub', {
                    get: () => '',
                });
                Object.defineProperty(navigator, 'userAgentData', {
                    get: () => ({
                        brands: [
                            { brand: 'Google Chrome', version: '120' },
                            { brand: 'Chromium', version: '120' },
                            { brand: 'Not=A?Brand', version: '8' }
                        ],
                        mobile: false,
                        platform: 'Windows'
                    }),
                });
            """)
            
            try:
                # Önce ana sayfaya git
                parsed_url = urlparse(url)
                base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
                print(f"[DEBUG] Ana sayfa kontrol ediliyor: {base_url}")
                await page.goto(base_url, wait_until="domcontentloaded", timeout=15000)
                await page.wait_for_timeout(3000)
                
                # Ürün sayfasına git
                print(f"[DEBUG] Ürün sayfasına gidiliyor: {url}")
                await page.goto(url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(5000)
                
                # Access Denied kontrolü
                page_title = await page.title()
                page_content = await page.text_content('body')
                
                if "access denied" in page_title.lower() or "access denied" in page_content.lower():
                    print(f"[HATA] Access Denied sayfası tespit edildi!")
                    return {
                        "id": str(uuid.uuid4()),
                        "url": url,
                        "name": "Bot koruması - Erişim engellendi",
                        "price": "Fiyat bulunamadı",
                        "image": None,
                        "brand": "Zara",
                        "sizes": []
                    }
                
            except Exception as e:
                print(f"[HATA] Sayfa yüklenemedi: {e}")

            # Başlık - Basit yaklaşım
            title = None
            try:
                # H1 etiketlerini dene
                h1_elements = await page.locator('h1').all()
                for h1 in h1_elements:
                    text = await h1.text_content()
                    if text and len(text.strip()) > 3:
                        title = text.strip()
                        break
                
                # H1 bulunamazsa title etiketini kullan
                if not title:
                    title = await page.title()
                
                if title:
                    title = title.upper()
                    # Temizle
                    title = re.sub(r'[^\w\s\-\.]', '', title)
                    title = re.sub(r'\s+', ' ', title).strip()
                    
            except Exception as e:
                print(f"[HATA] Başlık çekilemedi: {e}")
                title = "Başlık bulunamadı"

            # Görsel - Basit yaklaşım
            image = None
            try:
                # İlk geçerli img etiketini bul
                img_elements = await page.locator('img').all()
                for img in img_elements:
                    src = await img.get_attribute('src')
                    if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                        if src.startswith('//'):
                            src = 'https:' + src
                        elif src.startswith('/'):
                            base_url = '/'.join(url.split('/')[:3])
                            src = base_url + src
                        image = src
                        break
                        
            except Exception as e:
                print(f"[HATA] Görsel çekilemedi: {e}")
                image = None

            # Fiyat - Basit yaklaşım
            price = None
            try:
                # Tüm metni al ve fiyat ara
                page_text = await page.text_content('body')
                price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                match = price_pattern.search(page_text)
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

            print(f"[DEBUG] Scraping başarılı: {url}")
            print(f"[DEBUG] Başlık: {title}")
            print(f"[DEBUG] Fiyat: {price}")
            print(f"[DEBUG] Marka: {brand}")
            
            return {
                "id": str(uuid.uuid4()),
                "url": url,
                "name": title.strip() if title else "İsim bulunamadı",
                "price": price,
                "image": image,
                "brand": brand,
                "sizes": []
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
            print(f"[DEBUG] URL alındı: {product_url}")
            try:
                product = asyncio.run(scrape_product(product_url))
                print(f"[DEBUG] Scraping sonucu: {product}")
                if product:
                    products.append(product)
                    print(f"[DEBUG] Ürün eklendi. Toplam ürün sayısı: {len(products)}")
                else:
                    print(f"[HATA] Ürün None döndü!")
                    # Hata durumunda da basit bir ürün ekle
                    products.append({
                        "id": str(uuid.uuid4()),
                        "url": product_url,
                        "name": "Veri çekilemedi",
                        "price": "Fiyat bulunamadı",
                        "image": None,
                        "brand": "Bilinmiyor",
                        "sizes": []
                    })
                    print(f"[DEBUG] Hata ürünü eklendi. Toplam ürün sayısı: {len(products)}")
            except Exception as e:
                print(f"[HATA] Scraping sırasında hata: {e}")
                import traceback
                traceback.print_exc()
                # Hata durumunda da basit bir ürün ekle
                products.append({
                    "id": str(uuid.uuid4()),
                    "url": product_url,
                    "name": "Hata oluştu",
                    "price": "Fiyat bulunamadı",
                    "image": None,
                    "brand": "Bilinmiyor",
                    "sizes": []
                })
        return redirect(url_for("index"))
    
    print(f"[DEBUG] Ana sayfa yüklendi. Toplam ürün sayısı: {len(products)}")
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