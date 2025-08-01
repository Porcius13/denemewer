import uuid
import asyncio
import re
import traceback
import os
import json
import hashlib
import time
from flask import Flask, render_template, request, redirect, url_for, jsonify, session, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
from models import init_db, User, Product, Collection
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("[UYARI] python-dotenv yüklü değil, .env dosyası yüklenmeyecek")
    pass

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'favit-secret-key-2025')

# Simple cache for scraping results
scraping_cache = {}
CACHE_DURATION = 3600  # 1 hour cache

def get_cache_key(url):
    """URL için cache key oluştur"""
    return hashlib.md5(url.encode()).hexdigest()

def get_cached_result(url):
    """Cache'den sonuç al"""
    cache_key = get_cache_key(url)
    if cache_key in scraping_cache:
        cached_data, timestamp = scraping_cache[cache_key]
        if time.time() - timestamp < CACHE_DURATION:
            return cached_data
    return None

def set_cached_result(url, data):
    """Sonucu cache'e kaydet"""
    cache_key = get_cache_key(url)
    scraping_cache[cache_key] = (data, time.time())

# Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# CSP Headers
@app.after_request
def add_security_headers(response):
    response.headers['Content-Security-Policy'] = "default-src 'self' 'unsafe-inline' 'unsafe-eval'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self'"
    return response

@login_manager.user_loader
def load_user(user_id):
    return User.get_by_id(user_id)

# Veritabanını başlat
init_db()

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
    
    # Check cache
    cached_data = get_cached_result(url)
    if cached_data:
        print(f"[DEBUG] Cache'ten veri alındı: {url}")
        return cached_data
    
    # Marka tespiti
    brand = "Bilinmiyor"
    try:
        # URL'den marka tespiti
        if "zara.com" in url:
            brand = "Zara"
        elif "mango.com" in url:
            brand = "Mango"
        elif "bershka.com" in url:
            brand = "Bershka"
        elif "pullandbear.com" in url:
            brand = "Pull&Bear"
        elif "boyner.com" in url:
            brand = "Boyner"
        elif "catiuniform.com" in url:
            brand = "Çatı Uniform"
        elif "mavi.com" in url:
            brand = "Mavi"
        elif "ontrailstore.com" in url:
            brand = "Ontrail Store"
        elif "wwfmarket.com" in url:
            brand = "WWF Market"
        elif "superstep.com.tr" in url:
            brand = "Superstep"
        else:
            # Sayfa içeriğinden marka arama
            page_text = await page.text_content()
            brand_patterns = [
                r'Marka\s*:\s*([^\n\r]+)',
                r'Brand\s*:\s*([^\n\r]+)',
                r'Üretici\s*:\s*([^\n\r]+)',
                r'Manufacturer\s*:\s*([^\n\r]+)'
            ]
            
            for pattern in brand_patterns:
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    brand = match.group(1).strip()
                break
                
    except Exception as e:
        print(f"[HATA] Marka tespit edilemedi: {e}")
        brand = "Bilinmiyor"
    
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
                    
                    # Site-spesifik başlık çekme
                    if not title or title == "Başlık bulunamadı":
                        if "catiuniform.com" in url:
                            # Çatı Uniform için özel başlık selector'ları
                            cati_title_selectors = [
                                'h1.product-name',
                                'h1.product-title',
                                'h1.title',
                                '.product-name',
                                '.product-title'
                            ]
                            for selector in cati_title_selectors:
                                try:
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
                        
                        elif "mavi.com" in url:
                            # Mavi için özel başlık selector'ları
                            mavi_title_selectors = [
                                'h1[data-testid="product-title"]',
                                'h1.product-title',
                                'h1.title',
                                '.product-name',
                                '.product-title'
                            ]
                            for selector in mavi_title_selectors:
                                try:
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
                        
                        elif "ontrailstore.com" in url:
                            # Ontrail Store için özel başlık selector'ları
                            ontrail_title_selectors = [
                                'h1.product-title',
                                'h1.title',
                                '.product-name',
                                '.product-title'
                            ]
                            for selector in ontrail_title_selectors:
                                try:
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
                        
                        elif "wwfmarket.com" in url:
                            # WWF Market için özel başlık selector'ları
                            wwf_title_selectors = [
                                'h1.product-name',
                                'h1.product-title',
                                'h1.title',
                                '.product-name',
                                '.product-title'
                            ]
                            for selector in wwf_title_selectors:
                                try:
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
                        
                        elif "superstep.com.tr" in url:
                            # Superstep için özel başlık selector'ları
                            superstep_title_selectors = [
                                'h1.product-name',
                                'h1.product-title',
                                'h1.title',
                                '.product-name',
                                '.product-title'
                            ]
                            for selector in superstep_title_selectors:
                                try:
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
                        
                        elif "catiuniform.com" in url:
                            # Çatı Uniform için özel selector'lar
                            cati_selectors = [
                                'img[class*="product-image"]',
                                'img[class*="main-image"]',
                                'img[src*="catiuniform"]',
                                'img[alt*="ürün"]',
                                'img[alt*="product"]'
                            ]
                            for selector in cati_selectors:
                                try:
                                    img = await page.query_selector(selector)
                                    if img:
                                        src = await img.get_attribute('src')
                                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            image = src
                                            break
                                except:
                                    continue
                        
                        elif "mavi.com" in url:
                            # Mavi için özel selector'lar
                            mavi_selectors = [
                                'img[data-testid="product-image"]',
                                'img[class*="product-image"]',
                                'img[class*="main-image"]',
                                'img[src*="mavi"]',
                                'img[alt*="ürün"]'
                            ]
                            for selector in mavi_selectors:
                                try:
                                    img = await page.query_selector(selector)
                                    if img:
                                        src = await img.get_attribute('src')
                                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            image = src
                                            break
                                except:
                                    continue
                        
                        elif "ontrailstore.com" in url:
                            # Ontrail Store için özel selector'lar
                            ontrail_selectors = [
                                'img[class*="product-image"]',
                                'img[class*="main-image"]',
                                'img[src*="ontrail"]',
                                'img[alt*="product"]',
                                'img[alt*="ürün"]'
                            ]
                            for selector in ontrail_selectors:
                                try:
                                    img = await page.query_selector(selector)
                                    if img:
                                        src = await img.get_attribute('src')
                                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            image = src
                                            break
                                except:
                                    continue
                        
                        elif "wwfmarket.com" in url:
                            # WWF Market için özel selector'lar
                            wwf_selectors = [
                                'img[class*="product-image"]',
                                'img[class*="main-image"]',
                                'img[src*="wwfmarket"]',
                                'img[alt*="ürün"]',
                                'img[alt*="product"]'
                            ]
                            for selector in wwf_selectors:
                                try:
                                    img = await page.query_selector(selector)
                                    if img:
                                        src = await img.get_attribute('src')
                                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            image = src
                                            break
                                except:
                                    continue
                        
                        elif "superstep.com.tr" in url:
                            # Superstep için özel selector'lar
                            superstep_selectors = [
                                'img[class*="product-image"]',
                                'img[class*="main-image"]',
                                'img[src*="superstep"]',
                                'img[alt*="ürün"]',
                                'img[alt*="product"]'
                            ]
                            for selector in superstep_selectors:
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
                    
                    # Görsel URL'ini düzelt - Relative path'leri absolute URL'e çevir
                    if image:
                        if image.startswith('//'):
                            # Protocol-relative URL
                            image = 'https:' + image
                        elif image.startswith('/'):
                            # Root-relative URL
                            from urllib.parse import urlparse
                            parsed_url = urlparse(url)
                            image = f"{parsed_url.scheme}://{parsed_url.netloc}{image}"
                        elif not image.startswith('http'):
                            # Relative URL
                            from urllib.parse import urljoin
                            image = urljoin(url, image)
                            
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
                    
                    # Site-spesifik fiyat çekme
                    if not price or price == "Fiyat bulunamadı":
                        if "catiuniform.com" in url:
                            # Çatı Uniform için özel fiyat selector'ları
                            cati_price_selectors = [
                                '.price',
                                '.product-price',
                                '[class*="price"]',
                                'span:contains("₺")',
                                'div:contains("₺")'
                            ]
                            for selector in cati_price_selectors:
                                try:
                                    price_elements = await page.query_selector_all(selector)
                                    for element in price_elements:
                                        text = await element.text_content()
                                        if text and ('₺' in text or 'TL' in text):
                                            price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                                            match = price_pattern.search(text)
                                            if match:
                                                price = match.group(1)
                                                break
                                    if price and price != "Fiyat bulunamadı":
                                        break
                                except:
                                    continue
                        
                        elif "mavi.com" in url:
                            # Mavi için özel fiyat selector'ları
                            mavi_price_selectors = [
                                '[data-testid="product-price"]',
                                '.price',
                                '.product-price',
                                '[class*="price"]'
                            ]
                            for selector in mavi_price_selectors:
                                try:
                                    price_elements = await page.query_selector_all(selector)
                                    for element in price_elements:
                                        text = await element.text_content()
                                        if text and ('₺' in text or 'TL' in text):
                                            price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                                            match = price_pattern.search(text)
                                            if match:
                                                price = match.group(1)
                                                break
                                    if price and price != "Fiyat bulunamadı":
                                        break
                                except:
                                    continue
                        
                        elif "ontrailstore.com" in url:
                            # Ontrail Store için özel fiyat selector'ları
                            ontrail_price_selectors = [
                                '.price',
                                '.product-price',
                                '[class*="price"]',
                                'span:contains("TL")'
                            ]
                            for selector in ontrail_price_selectors:
                                try:
                                    price_elements = await page.query_selector_all(selector)
                                    for element in price_elements:
                                        text = await element.text_content()
                                        if text and ('₺' in text or 'TL' in text):
                                            price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                                            match = price_pattern.search(text)
                                            if match:
                                                price = match.group(1)
                                                break
                                    if price and price != "Fiyat bulunamadı":
                                        break
                                except:
                                    continue
                        
                        elif "wwfmarket.com" in url:
                            # WWF Market için özel fiyat selector'ları
                            wwf_price_selectors = [
                                '.price',
                                '.product-price',
                                '[class*="price"]',
                                'span:contains("₺")'
                            ]
                            for selector in wwf_price_selectors:
                                try:
                                    price_elements = await page.query_selector_all(selector)
                                    for element in price_elements:
                                        text = await element.text_content()
                                        if text and ('₺' in text or 'TL' in text):
                                            price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                                            match = price_pattern.search(text)
                                            if match:
                                                price = match.group(1)
                                                break
                                    if price and price != "Fiyat bulunamadı":
                                        break
                                except:
                                    continue
                        
                        elif "superstep.com.tr" in url:
                            # Superstep için özel fiyat selector'ları
                            superstep_price_selectors = [
                                '.price',
                                '.product-price',
                                '[class*="price"]',
                                'span:contains("₺")'
                            ]
                            for selector in superstep_price_selectors:
                                try:
                                    price_elements = await page.query_selector_all(selector)
                                    for element in price_elements:
                                        text = await element.text_content()
                                        if text and ('₺' in text or 'TL' in text):
                                            price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                                            match = price_pattern.search(text)
                                            if match:
                                                price = match.group(1)
                                                break
                                    if price and price != "Fiyat bulunamadı":
                                        break
                                except:
                                    continue
                            
                except Exception as e:
                    print(f"[HATA] Fiyat çekilemedi: {e}")
                    price = "Fiyat bulunamadı"

                print(f"[DEBUG] Çekilen başlık: {title}")
                print(f"[DEBUG] Çekilen fiyat: {price}")
                print(f"[DEBUG] Çekilen marka: {brand}")
                print(f"[DEBUG] Çekilen görsel: {image}")
                
                result = {
                    "id": str(uuid.uuid4()),
                    "url": url,
                    "name": title.strip() if title else "İsim bulunamadı",
                    "price": price,
                    "image": image,
                    "brand": brand,
                    "sizes": []
                }
                set_cached_result(url, result)
                return result
                
            finally:
                await browser.close()

    except Exception as e:
        print(f"[HATA] Scraping başarısız: {e}")
        traceback.print_exc()
        result = {
            "id": str(uuid.uuid4()),
            "url": url,
            "name": "Scraping hatası - Lütfen URL'yi kontrol edin",
            "price": "Fiyat bulunamadı",
            "image": None,
            "brand": brand,
            "sizes": []
        }
        set_cached_result(url, result)
        return result

@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("index.html")

@app.route("/dashboard")
@login_required
def dashboard():
    products = current_user.get_products()
    return render_template("dashboard.html", products=products)

@app.route("/profile/<profile_url>")
def public_profile(profile_url):
    user = User.get_by_profile_url(profile_url)
    if not user:
        flash("Kullanıcı bulunamadı", "error")
        return redirect(url_for("index"))
    
    products = user.get_products()
    return render_template("public_profile.html", user=user, products=products)

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        user = User.get_by_username(username)
        if user and user.check_password(password):
            login_user(user)
            flash("Başarıyla giriş yaptınız!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Kullanıcı adı veya şifre hatalı", "error")
    
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        
        try:
            # Email kontrolü ekle
            if User.get_by_email(email):
                flash("Bu email adresi zaten kullanılıyor", "error")
                return render_template("register.html")
            
            user = User.create(username, email, password)
            if user:
                login_user(user)
                flash("Hesabınız başarıyla oluşturuldu!", "success")
                return redirect(url_for("dashboard"))
            else:
                flash("Kayıt sırasında bir hata oluştu", "error")
        except Exception as e:
            print(f"[HATA] Kayıt hatası: {e}")
            flash("Kayıt sırasında bir hata oluştu", "error")
    
    return render_template("register.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Başarıyla çıkış yaptınız", "success")
    return redirect(url_for("index"))

@app.route("/add_product", methods=["POST"])
@login_required
def add_product():
    product_url = request.form.get("product_url")
    bulk_urls = request.form.get("bulk_urls")
    
    if product_url:
        try:
            product_data = asyncio.run(scrape_product(product_url))
            if product_data:
                Product.create(
                    current_user.id,
                    product_data['name'],
                    product_data['price'],
                    product_data['image'],
                    product_data['brand'],
                    product_data['url']
                )
                flash(f"Ürün eklendi: {product_data['name']}", "success")
        except Exception as e:
            flash("Ürün eklenirken hata oluştu", "error")
            print(f"[HATA] Ürün eklenirken hata: {e}")
    
    elif bulk_urls:
        urls = [url.strip() for url in bulk_urls.split('\n') if url.strip()]
        added_count = 0
        for url in urls:
            try:
                product_data = asyncio.run(scrape_product(url))
                if product_data:
                    Product.create(
                        current_user.id,
                        product_data['name'],
                        product_data['price'],
                        product_data['image'],
                        product_data['brand'],
                        product_data['url']
                    )
                    added_count += 1
            except Exception as e:
                print(f"[HATA] Toplu ekleme hatası ({url}): {e}")
        
        if added_count > 0:
            flash(f"{added_count} ürün eklendi", "success")
    
    return redirect(url_for("dashboard"))

@app.route("/delete_product/<product_id>", methods=["POST"])
@login_required
def delete_product(product_id):
    Product.delete(product_id, current_user.id)
    flash("Ürün silindi", "success")
    return redirect(url_for("dashboard"))

# Koleksiyon route'ları
@app.route("/collections")
@login_required
def collections():
    """Kullanıcının koleksiyonlarını göster"""
    user_collections = Collection.get_user_collections(current_user.id)
    return render_template("collections.html", collections=user_collections)

@app.route("/collections/create", methods=["GET", "POST"])
@login_required
def create_collection():
    """Yeni koleksiyon oluştur"""
    if request.method == "POST":
        name = request.form.get("name")
        description = request.form.get("description")
        collection_type = request.form.get("type")
        privacy = request.form.get("privacy", "public")
        
        if name and collection_type:
            # Gizlilik ayarını boolean'a çevir
            is_public = privacy == "public"
            collection = Collection.create(current_user.id, name, description, collection_type, is_public)
            flash("Koleksiyon oluşturuldu", "success")
            return redirect(url_for("collections"))
        else:
            flash("Lütfen gerekli alanları doldurun", "error")
    
    return render_template("create_collection.html")

@app.route("/collections/<collection_id>")
@login_required
def view_collection(collection_id):
    """Koleksiyon detayını göster"""
    collection = Collection.get_by_id(collection_id)
    if not collection or collection.user_id != current_user.id:
        flash("Koleksiyon bulunamadı", "error")
        return redirect(url_for("collections"))
    
    products = collection.get_products()
    return render_template("view_collection.html", collection=collection, products=products)

@app.route("/collections/<collection_id>/add_product/<product_id>", methods=["POST"])
@login_required
def add_to_collection(collection_id, product_id):
    """Koleksiyona ürün ekle"""
    collection = Collection.get_by_id(collection_id)
    if not collection or collection.user_id != current_user.id:
        flash("Koleksiyon bulunamadı", "error")
        return redirect(url_for("collections"))
    
    if collection.add_product(product_id):
        flash("Ürün koleksiyona eklendi", "success")
    else:
        flash("Ürün zaten koleksiyonda", "error")
    
    return redirect(request.referrer or url_for("dashboard"))

@app.route("/collections/<collection_id>/remove_product/<product_id>", methods=["POST"])
@login_required
def remove_from_collection(collection_id, product_id):
    """Koleksiyondan ürün çıkar"""
    collection = Collection.get_by_id(collection_id)
    if not collection or collection.user_id != current_user.id:
        flash("Koleksiyon bulunamadı", "error")
        return redirect(url_for("collections"))
    
    collection.remove_product(product_id)
    flash("Ürün koleksiyondan çıkarıldı", "success")
    return redirect(request.referrer or url_for("collections"))

@app.route("/collections/<collection_id>/delete", methods=["POST"])
@login_required
def delete_collection(collection_id):
    """Koleksiyonu sil"""
    collection = Collection.get_by_id(collection_id)
    if not collection or collection.user_id != current_user.id:
        flash("Koleksiyon bulunamadı", "error")
        return redirect(url_for("collections"))
    
    collection.delete()
    flash("Koleksiyon silindi", "success")
    return redirect(url_for("collections"))

@app.route("/collection/<share_url>")
def public_collection(share_url):
    """Paylaşılan koleksiyonu göster"""
    collection = Collection.get_by_share_url(share_url)
    if not collection:
        flash("Koleksiyon bulunamadı", "error")
        return redirect(url_for("index"))
    
    user = User.get_by_id(collection.user_id)
    products = collection.get_products()
    return render_template("public_collection.html", collection=collection, user=user, products=products)





@app.errorhandler(405)
def method_not_allowed(e):
    return redirect(url_for("index"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5006))  # 5004 portuna değiştir
    debug_mode = False  # Debug modunu kapat
    app.run(host="0.0.0.0", port=port, debug=debug_mode, threaded=True)