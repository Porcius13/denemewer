import uuid
import re
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, request, redirect, url_for
from urllib.parse import urljoin, urlparse
import random
import time
import json
import asyncio
from playwright.async_api import async_playwright

app = Flask(__name__)
app.config['DEBUG'] = False  # CSP hatasını önlemek için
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

# Bot koruması olan siteler
BOT_PROTECTED_SITES = [
    "bershka.com",
    "zara.com",
    "stradivarius.com",
    "pullandbear.com",
    "mango.com"
]

def get_random_user_agent():
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/121.0"
    ]
    return random.choice(user_agents)

def is_bot_protected(url):
    """URL'nin bot koruması olan bir site olup olmadığını kontrol et"""
    parsed_url = urlparse(url)
    domain = parsed_url.netloc.lower()
    return any(site in domain for site in BOT_PROTECTED_SITES)

async def scrape_with_playwright(url):
    """Bot koruması olan siteler için Playwright kullan"""
    print(f"[DEBUG] Playwright ile scraping: {url}")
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
                }
            )
            
            page = await context.new_page()
            
            # Bot korumasını atlat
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
            """)
            
            try:
                # Önce ana sayfaya git
                parsed_url = urlparse(url)
                base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
                await page.goto(base_url, wait_until="domcontentloaded", timeout=15000)
                await page.wait_for_timeout(2000)
                
                # Ürün sayfasına git
                await page.goto(url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(3000)
                
            except Exception as e:
                print(f"[HATA] Sayfa yüklenemedi: {e}")
                return None

            # Başlık
            title = None
            try:
                # Siteye özel selector'lar
                if "bershka.com" in url:
                    title_selectors = [
                        'h1[data-testid="product-detail-name"]',
                        'h1[data-qa="product-name"]',
                        'h1[data-qa="product-title"]',
                        'h1[data-test="product-title"]',
                        'h1', '[class*="title"]', '[class*="name"]'
                    ]
                elif "zara.com" in url:
                    title_selectors = [
                        'h1[data-testid="product-detail-name"]',
                        'h1[data-qa="product-name"]',
                        'h1[data-qa="product-title"]',
                        'h1[data-test="product-title"]',
                        'h1', '[class*="title"]', '[class*="name"]'
                    ]
                elif "mango.com" in url:
                    title_selectors = [
                        'h1',
                        '[class*="product-title"]',
                        '[class*="product-name"]',
                        '[class*="title"]',
                        '[class*="name"]'
                    ]
                else:
                    title_selectors = ['h1', '[class*="title"]', '[class*="name"]']
                
                for sel in title_selectors:
                    try:
                        elements = await page.locator(sel).all()
                        for element in elements:
                            text = await element.text_content()
                            if text and len(text.strip()) > 3:
                                title = text.strip()
                                break
                        if title:
                            break
                    except:
                        continue
                
                if not title:
                    title = await page.title()
                
                if title:
                    title = title.upper()
                    title = re.sub(r'[^\w\s\-\.]', '', title)
                    title = re.sub(r'\s+', ' ', title).strip()
                else:
                    title = "Başlık bulunamadı"
                    
            except Exception as e:
                print(f"[HATA] Başlık çekilemedi: {e}")
                title = "Başlık bulunamadı"

            # Görsel
            image = None
            try:
                if "bershka.com" in url:
                    img_selectors = [
                        'img[data-testid="product-detail-image"]',
                        'img[data-qa="product-image"]',
                        'img[class*="product"]',
                        'img[class*="image"]',
                        'img'
                    ]
                elif "zara.com" in url:
                    img_selectors = [
                        'img[data-testid="product-detail-image"]',
                        'img[data-qa="product-image"]',
                        'img[class*="product"]',
                        'img[class*="image"]',
                        'img'
                    ]
                elif "mango.com" in url:
                    img_selectors = [
                        'img[class*="product"]',
                        'img[class*="image"]',
                        'img[alt*="elbise"]',
                        'img[alt*="gömlek"]',
                        'img[alt*="pantolon"]',
                        'img'
                    ]
                else:
                    img_selectors = ['img']
                
                for sel in img_selectors:
                    try:
                        img_elements = await page.locator(sel).all()
                        for img in img_elements:
                            src = await img.get_attribute('src')
                            if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                if src.startswith('//'):
                                    src = 'https:' + src
                                elif src.startswith('/'):
                                    src = urljoin(url, src)
                                image = src
                                break
                        if image:
                            break
                    except:
                        continue
                        
            except Exception as e:
                print(f"[HATA] Görsel çekilemedi: {e}")
                image = None

            # Fiyat
            price = None
            try:
                if "bershka.com" in url:
                    price_selectors = [
                        'span[data-testid="product-detail-price"]',
                        'span[data-qa="product-price"]',
                        'span[class*="price"]',
                        'span[class*="amount"]',
                        '[class*="price"]',
                        '[class*="amount"]'
                    ]
                elif "zara.com" in url:
                    price_selectors = [
                        'span[data-testid="product-detail-price"]',
                        'span[data-qa="product-price"]',
                        'span[class*="price"]',
                        'span[class*="amount"]',
                        '[class*="price"]',
                        '[class*="amount"]'
                    ]
                elif "mango.com" in url:
                    price_selectors = [
                        '[class*="price"]',
                        '[class*="amount"]',
                        '[class*="fiyat"]',
                        'span[class*="price"]',
                        'span[class*="amount"]',
                        'div[class*="price"]',
                        'div[class*="amount"]'
                    ]
                else:
                    price_selectors = ['[class*="price"]', '[class*="amount"]']
                
                for sel in price_selectors:
                    try:
                        elements = await page.locator(sel).all()
                        for element in elements:
                            text = await element.text_content()
                            if text and ('₺' in text or 'TL' in text):
                                price = text.strip()
                                break
                        if price:
                            break
                    except:
                        continue
                
                if not price:
                    # Regex ile tüm sayfada ara
                    page_text = await page.text_content('body')
                    price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                    match = price_pattern.search(page_text)
                    if match:
                        price = match.group(1)
                    
            except Exception as e:
                print(f"[HATA] Fiyat çekilemedi: {e}")
                price = "Fiyat bulunamadı"
                
            if not price:
                price = "Fiyat bulunamadı"

            # Marka
            brand = "Bilinmiyor"
            try:
                parsed_url = urlparse(url)
                domain = parsed_url.netloc.lower()
                for brand_domain, brand_name in BRANDS:
                    if brand_domain in domain:
                        brand = brand_name
                        break
            except Exception as e:
                print(f"[HATA] Marka çekilemedi: {e}")

            print(f"[DEBUG] Playwright scraping başarılı: {url}")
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
        print(f"[HATA] Playwright genel hata: {e}")
        traceback.print_exc()
        return None
    finally:
        if browser:
            await browser.close()

def scrape_with_requests(url):
    """Normal siteler için requests kullan"""
    print(f"[DEBUG] Requests ile scraping: {url}")
    
    # Marka tespiti
    brand = "Bilinmiyor"
    try:
        parsed_url = urlparse(url)
        domain = parsed_url.netloc.lower()
        for brand_domain, brand_name in BRANDS:
            if brand_domain in domain:
                brand = brand_name
                break
    except:
        pass
    
    # Çoklu deneme stratejisi
    for attempt in range(3):
        try:
            print(f"[DEBUG] Deneme {attempt + 1}/3")
            
            # Farklı header setleri
            header_sets = [
                {
                    "User-Agent": get_random_user_agent(),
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
                    "Referer": "https://www.google.com/",
                },
                {
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
                    "Accept-Encoding": "gzip, deflate",
                    "Connection": "keep-alive",
                    "Referer": "https://www.google.com/",
                },
                {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
                    "Accept-Encoding": "gzip, deflate",
                    "Connection": "keep-alive",
                    "Upgrade-Insecure-Requests": "1",
                }
            ]
            
            headers = header_sets[attempt]
            
            # Önce ana sayfaya git
            try:
                base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
                base_response = requests.get(base_url, headers=headers, timeout=10)
                time.sleep(1)
            except:
                pass
            
            # Ürün sayfasına git
            response = requests.get(url, headers=headers, timeout=20)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Başlık
                title = None
                try:
                    h1_tags = soup.find_all('h1')
                    for h1 in h1_tags:
                        if h1.get_text().strip():
                            title = h1.get_text().strip()
                            break
                    
                    if not title:
                        title_tag = soup.find('title')
                        if title_tag:
                            title = title_tag.get_text().strip()
                    
                    if title:
                        title = title.upper()
                        title = re.sub(r'[^\w\s\-\.]', '', title)
                        title = re.sub(r'\s+', ' ', title).strip()
                    else:
                        title = "Başlık bulunamadı"
                        
                except Exception as e:
                    print(f"[HATA] Başlık çekilemedi: {e}")
                    title = "Başlık bulunamadı"

                # Görsel
                image = None
                try:
                    img_tags = soup.find_all('img')
                    for img in img_tags:
                        src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
                        if src:
                            if src.startswith('//'):
                                src = 'https:' + src
                            elif src.startswith('/'):
                                src = urljoin(url, src)
                            elif not src.startswith('http'):
                                src = urljoin(url, src)
                            
                            if any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                image = src
                                break
                                
                except Exception as e:
                    print(f"[HATA] Görsel çekilemedi: {e}")
                    image = None

                # Fiyat
                price = None
                try:
                    page_text = soup.get_text()
                    price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                    match = price_pattern.search(page_text)
                    if match:
                        price = match.group(1)
                    else:
                        price = "Fiyat bulunamadı"
                            
                except Exception as e:
                    print(f"[HATA] Fiyat çekilemedi: {e}")
                    price = "Fiyat bulunamadı"

                print(f"[DEBUG] Requests scraping başarılı: {url}")
                return {
                    "id": str(uuid.uuid4()),
                    "url": url,
                    "name": title.strip() if title else "İsim bulunamadı",
                    "price": price,
                    "image": image,
                    "brand": brand,
                    "sizes": []
                }
            
            elif response.status_code == 403:
                print(f"[DEBUG] 403 hatası - deneme {attempt + 1}")
                time.sleep(2)
                continue
            else:
                print(f"[DEBUG] HTTP {response.status_code} hatası")
                break
                
        except Exception as e:
            print(f"[HATA] Deneme {attempt + 1} başarısız: {e}")
            time.sleep(2)
            continue
    
    # Tüm denemeler başarısız
    print(f"[HATA] Requests ile tüm denemeler başarısız: {url}")
    return None

def scrape_product(url):
    print(f"[DEBUG] Scraping başlıyor: {url}")
    
    # Marka tespiti
    brand = "Bilinmiyor"
    try:
        parsed_url = urlparse(url)
        domain = parsed_url.netloc.lower()
        for brand_domain, brand_name in BRANDS:
            if brand_domain in domain:
                brand = brand_name
                break
    except:
        pass
    
    # Bot koruması kontrolü
    if is_bot_protected(url):
        print(f"[DEBUG] Bot koruması tespit edildi, Playwright kullanılıyor")
        try:
            result = asyncio.run(scrape_with_playwright(url))
            if result:
                return result
            else:
                # Playwright başarısız, hata mesajı ile ürün döndür
                return {
                    "id": str(uuid.uuid4()),
                    "url": url,
                    "name": "Bot koruması - Veri çekilemedi",
                    "price": "Fiyat bulunamadı",
                    "image": None,
                    "brand": brand,
                    "sizes": []
                }
        except Exception as e:
            print(f"[HATA] Playwright başarısız: {e}")
            # Hata durumunda da ürün döndür
            return {
                "id": str(uuid.uuid4()),
                "url": url,
                "name": "Bot koruması - Hata oluştu",
                "price": "Fiyat bulunamadı",
                "image": None,
                "brand": brand,
                "sizes": []
            }
    else:
        print(f"[DEBUG] Normal site, requests kullanılıyor")
        result = scrape_with_requests(url)
        if result:
            return result
        else:
            # Requests başarısız, hata mesajı ile ürün döndür
            return {
                "id": str(uuid.uuid4()),
                "url": url,
                "name": "Veri çekilemedi",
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
            product = scrape_product(product_url)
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