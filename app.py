import uuid
import re
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, request, redirect, url_for
from urllib.parse import urljoin, urlparse
import random
import time
import json
import os

app = Flask(__name__, static_folder="static", template_folder="templates")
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

def get_random_user_agent():
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 OPR/106.0.0.0",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1.2 Mobile/15E148 Safari/604.1",
        # H&M için özel user agent'lar
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
    ]
    return random.choice(user_agents)

def extract_from_json_ld(soup):
    """JSON-LD structured data'dan ürün bilgilerini çek"""
    try:
        scripts = soup.find_all('script', type='application/ld+json')
        for script in scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict):
                    if data.get('@type') == 'Product':
                        return {
                            'name': data.get('name', ''),
                            'price': data.get('offers', {}).get('price', ''),
                            'image': data.get('image', '')
                        }
            except:
                continue
    except:
        pass
    return None

def extract_from_meta_tags(soup):
    """Meta tag'lerden ürün bilgilerini çek"""
    try:
        title = ''
        price = ''
        image = ''
        
        # Title meta tags
        title_meta = soup.find('meta', property='og:title') or soup.find('meta', attrs={'name': 'title'})
        if title_meta:
            title = title_meta.get('content', '')
        
        # Price meta tags
        price_meta = soup.find('meta', property='product:price:amount') or soup.find('meta', attrs={'name': 'price'})
        if price_meta:
            price = price_meta.get('content', '')
        
        # Image meta tags
        image_meta = soup.find('meta', property='og:image') or soup.find('meta', attrs={'name': 'image'})
        if image_meta:
            image = image_meta.get('content', '')
        
        return {'name': title, 'price': price, 'image': image}
    except:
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
    
    # Session oluştur
    session = requests.Session()
    
    # Cookie handling - site specific
    if "zara.com" in url:
        session.cookies.set("country", "TR", domain=".zara.com")
        session.cookies.set("language", "tr", domain=".zara.com")
    elif "hm.com" in url:
        # H&M için daha fazla cookie
        session.cookies.set("country", "TR", domain=".hm.com")
        session.cookies.set("language", "tr", domain=".hm.com")
        session.cookies.set("currency", "TRY", domain=".hm.com")
        session.cookies.set("store", "TR", domain=".hm.com")
    elif "mango.com" in url:
        session.cookies.set("country", "TR", domain=".mango.com")
        session.cookies.set("language", "tr", domain=".mango.com")
    
    # Çoklu deneme stratejisi
    for attempt in range(5):  # 3'ten 5'e çıkarıldı
        try:
            print(f"[DEBUG] Deneme {attempt + 1}/5")
            
            # Site-specific referer belirle
            if "zara.com" in url:
                referer = "https://www.google.com/search?q=zara+tr"
            elif "hm.com" in url:
                referer = "https://www.google.com/search?q=hm+tr"
            elif "mango.com" in url:
                referer = "https://www.google.com/search?q=mango+tr"
            else:
                referer = "https://www.google.com/"
            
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
                    "Referer": referer,
                },
                {
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
                    "Accept-Encoding": "gzip, deflate",
                    "Connection": "keep-alive",
                    "Referer": referer,
                },
                {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
                    "Accept-Encoding": "gzip, deflate",
                    "Connection": "keep-alive",
                    "Upgrade-Insecure-Requests": "1",
                },
                # H&M için özel header
                {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
                    "Accept-Encoding": "gzip, deflate, br",
                    "Connection": "keep-alive",
                    "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
                    "Sec-Ch-Ua-Mobile": "?0",
                    "Sec-Ch-Ua-Platform": '"Windows"',
                    "Sec-Fetch-Dest": "document",
                    "Sec-Fetch-Mode": "navigate",
                    "Sec-Fetch-Site": "none",
                    "Sec-Fetch-User": "?1",
                    "Upgrade-Insecure-Requests": "1",
                    "Referer": referer,
                },
                # H&M için mobile header
                {
                    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1.2 Mobile/15E148 Safari/604.1",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
                    "Accept-Encoding": "gzip, deflate",
                    "Connection": "keep-alive",
                    "Referer": referer,
                }
            ]
            
            # Header setini seç (modulo ile döngüsel)
            headers = header_sets[attempt % len(header_sets)]
            
            # Session'a header'ları ekle
            session.headers.update(headers)
            
            # Önce ana sayfaya git
            try:
                base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
                base_response = session.get(base_url, timeout=10)
                time.sleep(5)  # Daha uzun bekleme
            except:
                pass
            
            # Ürün sayfasına git
            response = session.get(url, timeout=20)
            
            # Debug: HTML içeriğini kaydet
            if response.status_code == 200:
                print(f"[DEBUG] HTML içeriği uzunluğu: {len(response.content)}")
                print(f"[DEBUG] İlk 500 karakter: {response.content[:500]}")
                
                # H&M için özel debug
                if "hm.com" in url:
                    print(f"[DEBUG] H&M sayfası - Status: {response.status_code}")
                    print(f"[DEBUG] H&M Headers: {dict(response.headers)}")
                    print(f"[DEBUG] H&M URL: {url}")
                    print(f"[DEBUG] H&M Request Headers: {dict(session.headers)}")
                
                # Mango için özel debug
                if "mango.com" in url:
                    print(f"[DEBUG] Mango sayfası - Status: {response.status_code}")
                    print(f"[DEBUG] Mango Headers: {dict(response.headers)}")
                    print(f"[DEBUG] Mango URL: {url}")
                    print(f"[DEBUG] Mango Request Headers: {dict(session.headers)}")
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # 1. JSON-LD'dan çek
                json_data = extract_from_json_ld(soup)
                if json_data and json_data.get('name'):
                    title = json_data['name'].upper()
                    price = json_data.get('price', 'Fiyat bulunamadı')
                    image = json_data.get('image', '')
                    print(f"[DEBUG] JSON-LD'dan çekildi: {title}")
                    return {
                        "id": str(uuid.uuid4()),
                        "url": url,
                        "name": title,
                        "price": price,
                        "image": image,
                        "brand": brand,
                        "sizes": []
                    }
                
                # 2. Meta tag'lerden çek
                meta_data = extract_from_meta_tags(soup)
                if meta_data and meta_data.get('name'):
                    title = meta_data['name'].upper()
                    price = meta_data.get('price', 'Fiyat bulunamadı')
                    image = meta_data.get('image', '')
                    print(f"[DEBUG] Meta tag'lerden çekildi: {title}")
                    return {
                        "id": str(uuid.uuid4()),
                        "url": url,
                        "name": title,
                        "price": price,
                        "image": image,
                        "brand": brand,
                        "sizes": []
                    }
                
                # 3. HTML'den manuel çek
                title = None
                try:
                    # H&M için özel parsing
                    if "hm.com" in url:
                        # H&M'de ürün adı genelde h1 veya data-testid ile gelir
                        product_name = soup.find('h1', {'data-testid': 'product-name'})
                        if not product_name:
                            product_name = soup.find('h1', class_='product-name')
                        if not product_name:
                            product_name = soup.find('h1')
                        if product_name:
                            title = product_name.get_text().strip()
                            print(f"[DEBUG] H&M ürün adı bulundu: {title}")
                    
                    # Mango için özel parsing
                    elif "mango.com" in url:
                        # Mango'da ürün adı genelde data-testid ile gelir
                        product_name = soup.find('h1', {'data-testid': 'product-name'})
                        if product_name:
                            title = product_name.get_text().strip()
                        else:
                            # Alternatif: class ile arama
                            product_name = soup.find('h1', class_='product-name')
                            if product_name:
                                title = product_name.get_text().strip()
                    
                    # Genel H1 etiketlerini dene
                    if not title:
                        h1_tags = soup.find_all('h1')
                        for h1 in h1_tags:
                            if h1.get_text().strip():
                                title = h1.get_text().strip()
                                break
                    
                    # H1 bulunamazsa title etiketini kullan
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
                    # H&M için özel resim parsing
                    if "hm.com" in url:
                        img_tags = soup.find_all('img')
                        for img in img_tags:
                            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
                            if src and 'image.hm.com' in src:
                                # H&M resim URL'sini temizle (en yüksek kalite)
                                if '?imwidth=' in src:
                                    # En yüksek kaliteyi al (2160)
                                    src = src.split('?')[0] + '?imwidth=2160'
                                image = src
                                print(f"[DEBUG] H&M resim bulundu: {image}")
                                break
                    
                    # Genel resim parsing
                    if not image:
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
                    # H&M için özel fiyat parsing
                    if "hm.com" in url:
                        # H&M'de fiyat genelde data-testid ile gelir
                        price_element = soup.find('span', {'data-testid': 'price'})
                        if not price_element:
                            price_element = soup.find('span', class_='price')
                        if not price_element:
                            price_element = soup.find('div', {'data-testid': 'price'})
                        
                        if price_element:
                            price = price_element.get_text().strip()
                            print(f"[DEBUG] H&M fiyat bulundu: {price}")
                        else:
                            # Genel fiyat arama
                            page_text = soup.get_text()
                            price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                            match = price_pattern.search(page_text)
                            if match:
                                price = match.group(1)
                            else:
                                price = "Fiyat bulunamadı"
                    else:
                        # Genel fiyat parsing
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

                print(f"[DEBUG] HTML'den çekildi: {title}")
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
            print(f"[HATA] Deneme {attempt + 1} başarısız: {e}")
            print(f"[HATA] Exception type: {type(e).__name__}")
            import traceback
            print(f"[HATA] Traceback: {traceback.format_exc()}")
            time.sleep(2)
            continue
        
        # Response status kontrolü (try bloğunun dışında)
        if response.status_code == 403:
            print(f"[DEBUG] 403 hatası - deneme {attempt + 1}")
            # HTML'i dosyaya kaydet (debug için)
            try:
                with open(f"debug_hm_{attempt}.html", "w", encoding="utf-8") as f:
                    f.write(response.text)
                print(f"[DEBUG] HTML dosyaya kaydedildi: debug_hm_{attempt}.html")
            except:
                pass
            time.sleep(2)
            continue
        elif response.status_code != 200:
            print(f"[DEBUG] HTTP {response.status_code} - URL: {url}")
            print(f"[DEBUG] Response Headers: {dict(response.headers)}")
            print(f"[DEBUG] Request Headers: {dict(session.headers)}")
            print(f"[DEBUG] HTTP {response.status_code} hatası")
            break
    
    # Tüm denemeler başarısız
    print(f"[HATA] Tüm denemeler başarısız: {url}")
    return {
        "id": str(uuid.uuid4()),
        "url": url,
        "name": "Erişim engellendi",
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

# Free tier için health check
@app.route("/health")
def health():
    return {"status": "ok", "products_count": len(products)}

# Debug endpoint - son logları göster
@app.route("/debug")
def debug():
    import os
    debug_files = []
    for file in os.listdir("."):
        if file.startswith("debug_") and file.endswith(".html"):
            debug_files.append(file)
    
    return {
        "status": "debug",
        "debug_files": debug_files,
        "products_count": len(products)
    }

if __name__ == "__main__":
    # Render için port ayarı
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)