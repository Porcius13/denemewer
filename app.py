import uuid
import asyncio
import re
import traceback
import os
import json
from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

app = Flask(__name__)
app.secret_key = 'kataloggia-secret-key-2025'

# Ürünleri dosyada saklayalım
PRODUCTS_FILE = 'products.json'

def load_products():
    """Ürünleri dosyadan yükle"""
    try:
        if os.path.exists(PRODUCTS_FILE):
            with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"[HATA] Ürünler yüklenirken hata: {e}")
    return []

def save_products(products_list):
    """Ürünleri dosyaya kaydet"""
    try:
        with open(PRODUCTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(products_list, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[HATA] Ürünler kaydedilirken hata: {e}")

# Başlangıçta ürünleri yükle
products = load_products()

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
    ("kigili.com", "Kigili"),
    ("jackjones.com", "Jack & Jones"),
    ("selected.com", "Selected"),
    ("vakko.com", "Vakko"),
    ("beymen.com", "Beymen"),
    ("net-a-porter.com", "Net-a-Porter"),
    ("farfetch.com", "Farfetch"),
    ("asos.com", "ASOS"),
    ("zalando.com", "Zalando"),
    ("uniqlo.com", "Uniqlo"),
    ("gap.com", "Gap"),
    ("oldnavy.com", "Old Navy"),
    ("bananarepublic.com", "Banana Republic"),
    ("tommyhilfiger.com", "Tommy Hilfiger"),
    ("calvinklein.com", "Calvin Klein"),
    ("levis.com", "Levi's"),
    ("wrangler.com", "Wrangler"),
    ("diesel.com", "Diesel"),
    ("guess.com", "Guess"),
    ("esprit.com", "Esprit"),
    ("benetton.com", "Benetton"),
    ("sandro.com", "Sandro"),
    ("maje.com", "Maje"),
    ("claudiepierlot.com", "Claudie Pierlot"),
    ("comptoir-des-cotonniers.com", "Comptoir des Cotonniers"),
    ("promod.com", "Promod"),
    ("jennyfer.com", "Jennyfer"),
    ("pimkie.com", "Pimkie"),
    ("etam.com", "Etam"),
    ("cache-cache.com", "Cache Cache"),
    ("devred.com", "Devred"),
    ("camaieu.com", "Camaieu"),
    ("kiabi.com", "Kiabi"),
    ("camaieu.com", "Camaieu"),
    ("devred.com", "Devred"),
    ("cache-cache.com", "Cache Cache"),
    ("etam.com", "Etam"),
    ("pimkie.com", "Pimkie"),
    ("jennyfer.com", "Jennyfer"),
    ("promod.com", "Promod"),
    ("comptoir-des-cotonniers.com", "Comptoir des Cotonniers"),
    ("maje.com", "Maje"),
    ("sandro.com", "Sandro"),
    ("benetton.com", "Benetton"),
    ("esprit.com", "Esprit"),
    ("guess.com", "Guess"),
    ("diesel.com", "Diesel"),
    ("wrangler.com", "Wrangler"),
    ("levis.com", "Levi's"),
    ("calvinklein.com", "Calvin Klein"),
    ("tommyhilfiger.com", "Tommy Hilfiger"),
    ("bananarepublic.com", "Banana Republic"),
    ("oldnavy.com", "Old Navy"),
    ("gap.com", "Gap"),
    ("uniqlo.com", "Uniqlo"),
    ("zalando.com", "Zalando"),
    ("asos.com", "ASOS"),
    ("farfetch.com", "Farfetch"),
    ("net-a-porter.com", "Net-a-Porter"),
    ("beymen.com", "Beymen"),
    ("vakko.com", "Vakko"),
    ("selected.com", "Selected"),
    ("jackjones.com", "Jack & Jones"),
    ("kigili.com", "Kigili"),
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
    
    # Render'da headless mode kullan
    headless = True
    if os.environ.get('RENDER') or os.environ.get('PORT'):
        headless = True
    
    try:
        async with async_playwright() as p:
            # Browser'ı başlat - Production ayarları
            browser = await p.chromium.launch(
                headless=True,  # Her zaman headless kullan
                args=[
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-gpu',
                    '--disable-plugins',
                    '--disable-extensions',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding',
                    '--disable-features=TranslateUI',
                    '--disable-ipc-flooding-protection',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor',
                    '--disable-default-apps',
                    '--disable-sync',
                    '--disable-translate',
                    '--hide-scrollbars',
                    '--mute-audio',
                    '--no-default-browser-check',
                    '--no-pings',
                    '--disable-prompt-on-repost',
                    '--disable-hang-monitor',
                    '--disable-client-side-phishing-detection',
                    '--disable-component-update',
                    '--disable-domain-reliability',
                    '--disable-features=AudioServiceOutOfProcess',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-accelerated-2d-canvas',
                    '--no-first-run',
                    '--no-zygote',
                    '--single-process',
                    '--disable-background-networking',
                ]
            )
            
            try:
                # Context oluştur - Boyner'de çalışan ayarlar
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    viewport={'width': 1920, 'height': 1080},
                    locale='tr-TR',
                    timezone_id='Europe/Istanbul',
                    extra_http_headers={
                        'Accept-Language': 'tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7',
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
                        'Accept-Encoding': 'gzip, deflate, br',
                        'Referer': 'https://www.google.com/',
                        'Connection': 'keep-alive',
                        'Upgrade-Insecure-Requests': '1',
                        'Sec-Fetch-Dest': 'document',
                        'Sec-Fetch-Mode': 'navigate',
                        'Sec-Fetch-Site': 'none',
                        'Sec-Fetch-User': '?1',
                        'Cache-Control': 'max-age=0',
                        'DNT': '1',
                        'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
                        'Sec-Ch-Ua-Mobile': '?0',
                        'Sec-Ch-Ua-Platform': '"Windows"',
                    }
                )
                
                # Sayfa oluştur
                page = await context.new_page()
                
                # Bot korumasını aşmak için stealth script'ler - Boyner'de çalışan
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
                    window.chrome = {
                        runtime: {},
                    };
                """)
                
                # Site-specific navigation - Boyner'deki başarılı yaklaşım
                try:
                    if "mango.com" in url:
                        await page.goto("https://shop.mango.com/tr", wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(3000)
                    elif "zara.com" in url:
                        await page.goto("https://www.zara.com/tr/", wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(3000)
                    elif "bershka.com" in url:
                        await page.goto("https://www.bershka.com/tr/", wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(3000)
                    elif "boyner.com.tr" in url:
                        await page.goto("https://www.boyner.com.tr/", wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(3000)
                except:
                    pass
                
                # Ürün sayfasına git - Boyner'deki başarılı timeout
                await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                await page.wait_for_timeout(5000)
                
                # Sayfanın tam yüklenmesini bekle - Boyner'deki başarılı yaklaşım
                try:
                    await page.wait_for_load_state("networkidle", timeout=20000)
                except:
                    pass
                
                # Ek bekleme - Boyner'deki başarılı süre
                await page.wait_for_timeout(3000)
                
                # Başlık çek - Boyner'deki başarılı selectors
                title = None
                try:
                    title_selectors = [
                        'h1[data-testid="product-detail-name"]',
                        'h1.product-name',
                        'h1.product-title',
                        'h1.title',
                        'h1',
                        'title'
                    ]
                    
                    for selector in title_selectors:
                        try:
                            if selector == 'title':
                                title_element = await page.query_selector('title')
                                if title_element:
                                    title = await title_element.text_content()
                            else:
                                title_element = await page.query_selector(selector)
                                if title_element:
                                    title = await title_element.text_content()
                            
                            if title and title.strip():
                                title = title.strip().upper()
                                title = re.sub(r'[^\w\s\-\.]', '', title)
                                title = re.sub(r'\s+', ' ', title).strip()
                                break
                        except:
                            continue
                    
                    if not title:
                        title = "Başlık bulunamadı"
                        
                except Exception as e:
                    print(f"[HATA] Başlık çekilemedi: {e}")
                    title = "Başlık bulunamadı"

                # Görsel çek - Gelişmiş yaklaşım
                image = None
                try:
                    # Önce ürün görseli için özel selector'ları dene
                    product_img_selectors = [
                        'img[data-testid="product-detail-image"]',
                        'img[data-testid="product-image"]',
                        'img.product-detail-image',
                        'img.product-main-image',
                        'img.main-product-image',
                        'img[class*="product"][class*="image"]',
                        'img[class*="main"][class*="image"]',
                        'img[class*="detail"][class*="image"]',
                        'img[alt*="ürün"]',
                        'img[alt*="product"]',
                        'img[alt*="main"]',
                        'img[alt*="detail"]'
                    ]
                    
                    # Ürün görseli için özel arama
                    for selector in product_img_selectors:
                        try:
                            img_elements = await page.query_selector_all(selector)
                            for img in img_elements:
                                src = await img.get_attribute('src')
                                srcset = await img.get_attribute('srcset')
                                alt = await img.get_attribute('alt') or ''
                                
                                # Ürün görseli olup olmadığını kontrol et
                                if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                    # Logo, icon gibi küçük görselleri filtrele
                                    if not any(skip in src.lower() for skip in ['logo', 'icon', 'banner', 'header', 'footer']):
                                        # Boyut kontrolü (çok küçük görselleri filtrele)
                                        try:
                                            size = await img.bounding_box()
                                            if size and size['width'] > 100 and size['height'] > 100:
                                                image = src
                                                break
                                        except:
                                            image = src
                                            break
                                
                                # srcset kontrolü
                                if srcset and not image:
                                    srcset_urls = srcset.split(',')
                                    for srcset_url in srcset_urls:
                                        url_part = srcset_url.strip().split(' ')[0]
                                        if any(ext in url_part.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            if not any(skip in url_part.lower() for skip in ['logo', 'icon', 'banner']):
                                                image = url_part
                                                break
                                
                                if image:
                                    break
                            
                            if image:
                                break
                        except:
                            continue
                    
                    # Eğer ürün görseli bulunamadıysa, genel görsel arama
                    if not image:
                        general_img_selectors = [
                            'img[src*=".jpg"]',
                            'img[src*=".jpeg"]',
                            'img[src*=".webp"]',
                            'img[src*=".png"]'
                        ]
                        
                        for selector in general_img_selectors:
                            try:
                                img_elements = await page.query_selector_all(selector)
                                for img in img_elements:
                                    src = await img.get_attribute('src')
                                    
                                    if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                        # Filtreleme
                                        if not any(skip in src.lower() for skip in ['logo', 'icon', 'banner', 'header', 'footer', 'ad', 'ads']):
                                            # Boyut kontrolü
                                            try:
                                                size = await img.bounding_box()
                                                if size and size['width'] > 150 and size['height'] > 150:
                                                    image = src
                                                    break
                                            except:
                                                image = src
                                                break
                                
                                if image:
                                    break
                            except:
                                continue
                    
                    # Site-spesifik görsel çekme
                    if not image:
                        if "zara.com" in url:
                            # Zara için özel selector'lar
                            zara_selectors = [
                                'img[data-testid="product-detail-image"]',
                                'img[class*="product-image"]',
                                'img[class*="main-image"]',
                                'img[src*="zara"]'
                            ]
                            for selector in zara_selectors:
                                try:
                                    img = await page.query_selector(selector)
                                    if img:
                                        src = await img.get_attribute('src')
                                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            image = src
                                            break
                                except:
                                    continue
                        
                        elif "mango.com" in url:
                            # Mango için özel selector'lar
                            mango_selectors = [
                                'img[data-testid="product-image"]',
                                'img[class*="product"]',
                                'img[src*="mango"]'
                            ]
                            for selector in mango_selectors:
                                try:
                                    img = await page.query_selector(selector)
                                    if img:
                                        src = await img.get_attribute('src')
                                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            image = src
                                            break
                                except:
                                    continue
                        
                        elif "bershka.com" in url:
                            # Bershka için özel selector'lar
                            bershka_selectors = [
                                'img[data-testid="product-image"]',
                                'img[class*="product"]',
                                'img[src*="bershka"]'
                            ]
                            for selector in bershka_selectors:
                                try:
                                    img = await page.query_selector(selector)
                                    if img:
                                        src = await img.get_attribute('src')
                                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            image = src
                                            break
                                except:
                                    continue
                    
                    # Son çare: Regex ile arama
                    if not image:
                        page_content = await page.content()
                        img_pattern = re.compile(r'src=["\']([^"\']*\.(?:jpg|jpeg|webp|png)[^"\']*)["\']')
                        matches = img_pattern.findall(page_content)
                        
                        for match in matches:
                            if not any(skip in match.lower() for skip in ['logo', 'icon', 'banner', 'header', 'footer', 'ad', 'ads']):
                                image = match
                                break
                            
                except Exception as e:
                    print(f"[HATA] Görsel çekilemedi: {e}")
                    image = None

                # Fiyat çek - Boyner'deki başarılı yaklaşım
                price = None
                try:
                    price_selectors = [
                        '.product-sale',
                        '.product-price',
                        '.price',
                        'span.price',
                        'div.price',
                        'p.price',
                        '[data-testid="product-price"]',
                        '[class*="price"]',
                        'span',
                        'div',
                        'p'
                    ]
                    
                    for selector in price_selectors:
                        try:
                            price_elements = await page.query_selector_all(selector)
                            for element in price_elements:
                                text = await element.text_content()
                                if text and ('₺' in text or 'TL' in text):
                                    # Fiyat regex'i - Boyner'deki başarılı pattern
                                    price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                                    match = price_pattern.search(text)
                                    if match:
                                        price = match.group(1)
                                        break
                            
                            if price:
                                break
                        except:
                            continue
                    
                    # Regex fallback - Boyner'deki başarılı yaklaşım
                    if not price:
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
                print(f"[DEBUG] Çekilen görsel: {image}")
                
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
            "name": "Scraping hatası - Lütfen URL'yi kontrol edin",
            "price": "Fiyat bulunamadı",
            "image": None,
            "brand": brand,
            "sizes": []
        }

@app.route("/", methods=["GET", "POST"])
def index():
    global products
    
    if request.method == "POST":
        product_url = request.form.get("product_url")
        bulk_urls = request.form.get("bulk_urls")
        
        if product_url:
            try:
                # Async fonksiyonu çalıştır
                product = asyncio.run(scrape_product(product_url))
                if product:
                    products.append(product)
                    save_products(products)  # Ürünleri kaydet
                    print(f"[BAŞARILI] Ürün eklendi: {product['name']}")
            except Exception as e:
                print(f"[HATA] Ürün eklenirken hata: {e}")
                traceback.print_exc()
        
        elif bulk_urls:
            # Toplu URL ekleme
            urls = [url.strip() for url in bulk_urls.split('\n') if url.strip()]
            added_count = 0
            for url in urls:
                try:
                    product = asyncio.run(scrape_product(url))
                    if product:
                        products.append(product)
                        added_count += 1
                except Exception as e:
                    print(f"[HATA] Toplu ekleme hatası ({url}): {e}")
                    traceback.print_exc()
            
            if added_count > 0:
                save_products(products)  # Ürünleri kaydet
                print(f"[BAŞARILI] {added_count} ürün eklendi")
        
        return redirect(url_for("index"))
    
    return render_template("index.html", products=products)

@app.route("/delete/<id>", methods=["POST"])
def delete_product(id):
    global products
    original_count = len(products)
    products = [p for p in products if p.get("id") != id]
    
    if len(products) < original_count:
        save_products(products)  # Ürünleri kaydet
        print(f"[BAŞARILI] Ürün silindi: {id}")
    
    return redirect(url_for("index"))

@app.route("/api/scrape", methods=["POST"])
def api_scrape():
    """API endpoint for scraping products"""
    try:
        data = request.get_json()
        if not data or 'url' not in data:
            return jsonify({"error": "URL gerekli"}), 400
        
        url = data['url']
        product = asyncio.run(scrape_product(url))
        
        if product:
            products.append(product)
            return jsonify({"success": True, "product": product}), 200
        else:
            return jsonify({"error": "Ürün çekilemedi"}), 400
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/products", methods=["GET"])
def api_products():
    """API endpoint for getting all products"""
    return jsonify({"products": products})

@app.route("/api/clear", methods=["POST"])
def api_clear():
    """API endpoint for clearing all products"""
    global products
    products = []
    save_products(products)  # Boş listeyi kaydet
    return jsonify({"success": True, "message": "Tüm ürünler silindi"})

@app.errorhandler(405)
def method_not_allowed(e):
    return redirect(url_for("index"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get('FLASK_ENV') == 'development'
    app.run(host="0.0.0.0", port=port, debug=debug_mode, threaded=True)