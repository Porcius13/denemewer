import uuid
import asyncio
import re
import traceback
import os
import json
from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
from datetime import datetime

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
    
    print(f"[DEBUG] Marka tespit edildi: {brand}")
    
    # Render'da headless mode kullan
    headless = True
    if os.environ.get('RENDER') or os.environ.get('PORT'):
        headless = True
    
    try:
        print(f"[DEBUG] Browser başlatılıyor...")
        async with async_playwright() as p:
            # Browser'ı başlat - Hızlandırılmış ayarlar
            browser = await p.chromium.launch(
                headless=True,  # Her zaman headless kullan
                args=[
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-gpu',
                    '--disable-web-security',
                    '--disable-features=TranslateUI',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding',
                    '--disable-ipc-flooding-protection',
                    '--disable-hang-monitor',
                    '--disable-client-side-phishing-detection',
                    '--disable-component-update',
                    '--disable-domain-reliability',
                    '--disable-setuid-sandbox',
                    '--no-first-run',
                    '--no-zygote',
                    '--single-process',
                    '--disable-background-networking',
                    '--disable-default-apps',
                    '--disable-sync',
                    '--disable-translate',
                    '--hide-scrollbars',
                    '--mute-audio',
                    '--no-default-browser-check',
                    '--no-pings',
                    '--disable-prompt-on-repost',
                    '--disable-accelerated-2d-canvas',
                ]
            )
            
            try:
                print(f"[DEBUG] Context oluşturuluyor...")
                # Context oluştur - Hızlandırılmış ayarlar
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
                
                print(f"[DEBUG] Sayfa yükleniyor: {url}")
                # Bot korumasını aşmak için stealth script'ler - Hızlandırılmış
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
                
                # Hızlandırılmış navigation - Sadece gerekli siteler için
                try:
                    if "mango.com" in url:
                        print(f"[DEBUG] Mango site-specific navigation...")
                        await page.goto("https://shop.mango.com/tr", wait_until="domcontentloaded", timeout=10000)
                        await page.wait_for_timeout(1000)  # Azaltıldı
                    elif "zara.com" in url:
                        print(f"[DEBUG] Zara site-specific navigation...")
                        await page.goto("https://www.zara.com/tr/", wait_until="domcontentloaded", timeout=10000)
                        await page.wait_for_timeout(1000)  # Azaltıldı
                    elif "bershka.com" in url:
                        print(f"[DEBUG] Bershka site-specific navigation...")
                        await page.goto("https://www.bershka.com/tr/", wait_until="domcontentloaded", timeout=10000)
                        await page.wait_for_timeout(1000)  # Azaltıldı
                    elif "boyner.com.tr" in url:
                        print(f"[DEBUG] Boyner site-specific navigation...")
                        await page.goto("https://www.boyner.com.tr/", wait_until="domcontentloaded", timeout=10000)
                        await page.wait_for_timeout(1000)  # Azaltıldı
                except:
                    pass
                
                # Ürün sayfasına git - Hızlandırılmış timeout
                print(f"[DEBUG] Ürün sayfasına gidiliyor...")
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)  # 60s -> 30s
                await page.wait_for_timeout(2000)  # 5s -> 2s
                
                # Sayfanın tam yüklenmesini bekle - Hızlandırılmış
                try:
                    print(f"[DEBUG] Sayfa yüklenmesi bekleniyor...")
                    await page.wait_for_load_state("networkidle", timeout=10000)  # 20s -> 10s
                except:
                    pass
                
                # Ek bekleme - Hızlandırılmış süre
                await page.wait_for_timeout(1000)  # 3s -> 1s
                
                print(f"[DEBUG] Başlık çekiliyor...")
                # Başlık çek - Hızlandırılmış selectors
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

                print(f"[DEBUG] Görsel çekiliyor...")
                # Görsel çek - Hızlandırılmış yaklaşım
                image = None
                try:
                    # Önce ürün görseli için özel selector'ları dene - Hızlandırılmış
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
                    
                    # Ürün görseli için özel arama - Hızlandırılmış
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
                                    if not any(skip in src.lower() for skip in ['logo', 'icon', 'banner', 'header', 'footer', 'ad', 'ads']):
                                        # Boyut kontrolü (çok küçük görselleri filtrele) - Hızlandırılmış
                                        try:
                                            size = await img.bounding_box()
                                            if size and size['width'] > 100 and size['height'] > 150:  # 100 -> 150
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
                                
                        except Exception as e:
                            continue
                    
                    # Site-specific image selectors - Hızlandırılmış
                    if not image:
                        site_specific_selectors = {
                            "zara.com": [
                                'img[data-testid="product-detail-image"]',
                                'img.product-detail-image',
                                'img[class*="product"]'
                            ],
                            "mango.com": [
                                'img[data-testid="product-image"]',
                                'img.product-image',
                                'img[class*="product"]'
                            ],
                            "bershka.com": [
                                'img[data-testid="product-image"]',
                                'img.product-image',
                                'img[class*="product"]'
                            ]
                        }
                        
                        for domain, selectors in site_specific_selectors.items():
                            if domain in url:
                                for selector in selectors:
                                    try:
                                        img_elements = await page.query_selector_all(selector)
                                        for img in img_elements:
                                            src = await img.get_attribute('src')
                                            if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                                if not any(skip in src.lower() for skip in ['logo', 'icon', 'banner']):
                                                    try:
                                                        size = await img.bounding_box()
                                                        if size and size['width'] > 100 and size['height'] > 150:
                                                            image = src
                                                            break
                                                    except:
                                                        image = src
                                                        break
                                        if image:
                                            break
                                    except:
                                        continue
                                break
                    
                    # Regex fallback - Hızlandırılmış
                    if not image:
                        try:
                            page_content = await page.content()
                            img_patterns = [
                                r'https?://[^"\s]+\.(?:jpg|jpeg|webp|png)(?:\?[^"\s]*)?',
                                r'https?://[^"\s]+/product[^"\s]*\.(?:jpg|jpeg|webp|png)(?:\?[^"\s]*)?',
                                r'https?://[^"\s]+/images[^"\s]*\.(?:jpg|jpeg|webp|png)(?:\?[^"\s]*)?'
                            ]
                            
                            for pattern in img_patterns:
                                matches = re.findall(pattern, page_content, re.IGNORECASE)
                                for match in matches:
                                    if not any(skip in match.lower() for skip in ['logo', 'icon', 'banner', 'header', 'footer', 'ad', 'ads']):
                                        if any(ext in match.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            image = match
                                            break
                                if image:
                                    break
                        except:
                            pass
                    
                    if not image:
                        image = "https://via.placeholder.com/400x400?text=Görsel+Bulunamadı"
                        
                except Exception as e:
                    print(f"[HATA] Görsel çekilemedi: {e}")
                    image = "https://via.placeholder.com/400x400?text=Görsel+Bulunamadı"

                print(f"[DEBUG] Fiyat çekiliyor...")
                # Fiyat çek - Hızlandırılmış
                price = None
                try:
                    price_selectors = [
                        'span[data-testid="product-detail-price"]',
                        'span.price',
                        'span.product-price',
                        'span.current-price',
                        'span[class*="price"]',
                        'div[data-testid="product-detail-price"]',
                        'div.price',
                        'div.product-price',
                        'div.current-price',
                        'div[class*="price"]',
                        'p[data-testid="product-detail-price"]',
                        'p.price',
                        'p.product-price',
                        'p.current-price',
                        'p[class*="price"]'
                    ]
                    
                    for selector in price_selectors:
                        try:
                            price_element = await page.query_selector(selector)
                            if price_element:
                                price_text = await price_element.text_content()
                                if price_text:
                                    # Fiyat temizleme - Hızlandırılmış
                                    price = re.sub(r'[^\d\s,\.]', '', price_text).strip()
                                    if price:
                                        break
                        except:
                            continue
                    
                    if not price:
                        price = "Fiyat bulunamadı"
                        
                except Exception as e:
                    print(f"[HATA] Fiyat çekilemedi: {e}")
                    price = "Fiyat bulunamadı"

                # Ürün bilgilerini döndür
                product_info = {
                    "id": str(uuid.uuid4()),
                    "name": title,
                    "price": price,
                    "image": image,
                    "brand": brand,
                    "url": url,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                
                print(f"[DEBUG] Çekilen başlık: {title}")
                print(f"[DEBUG] Çekilen fiyat: {price}")
                print(f"[DEBUG] Çekilen marka: {brand}")
                print(f"[DEBUG] Çekilen görsel: {image}")
                print(f"[DEBUG] Scraping tamamlandı!")
                
                return product_info
                
            except PlaywrightTimeoutError as e:
                print(f"[HATA] Timeout hatası: {e}")
                return None
            except Exception as e:
                print(f"[HATA] Browser hatası: {e}")
                return None
            finally:
                await browser.close()
                
    except Exception as e:
        print(f"[HATA] Genel hata: {e}")
        return None

@app.route("/", methods=["GET", "POST"])
def index():
    global products
    
    if request.method == "POST":
        product_url = request.form.get("product_url")
        bulk_urls = request.form.get("bulk_urls")
        
        if product_url:
            try:
                print(f"[BAŞLATILIYOR] Ürün çekme: {product_url}")
                # Kullanıcı feedback'i için daha uzun bekleme
                import time
                time.sleep(1.5)  # 1.5 saniye bekleme
                
                # Async fonksiyonu çalıştır
                product = asyncio.run(scrape_product(product_url))
                if product:
                    products.append(product)
                    save_products(products)  # Ürünleri kaydet
                    print(f"[BAŞARILI] Ürün eklendi: {product['name']}")
                    # Başarı sonrası kısa bekleme
                    time.sleep(0.8)
                else:
                    print(f"[HATA] Ürün çekilemedi: {product_url}")
                    time.sleep(0.5)
            except Exception as e:
                print(f"[HATA] Ürün eklenirken hata: {e}")
                traceback.print_exc()
                time.sleep(0.5)
        
        elif bulk_urls:
            # Toplu URL ekleme
            urls = [url.strip() for url in bulk_urls.split('\n') if url.strip()]
            added_count = 0
            print(f"[BAŞLATILIYOR] Toplu ekleme: {len(urls)} URL")
            
            for i, url in enumerate(urls, 1):
                try:
                    print(f"[İŞLENİYOR] {i}/{len(urls)}: {url}")
                    product = asyncio.run(scrape_product(url))
                    if product:
                        products.append(product)
                        added_count += 1
                        print(f"[BAŞARILI] {i}/{len(urls)} eklendi: {product['name']}")
                    else:
                        print(f"[HATA] {i}/{len(urls)} çekilemedi: {url}")
                    
                    # Her ürün arasında bekleme
                    time.sleep(1.0)
                        
                except Exception as e:
                    print(f"[HATA] Toplu ekleme hatası ({url}): {e}")
                    traceback.print_exc()
                    time.sleep(0.5)
            
            if added_count > 0:
                save_products(products)  # Ürünleri kaydet
                print(f"[BAŞARILI] {added_count}/{len(urls)} ürün eklendi")
                # Toplu ekleme sonrası bekleme
                time.sleep(1.2)
        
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