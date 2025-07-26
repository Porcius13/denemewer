import uuid
import re
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, request, redirect, url_for
from urllib.parse import urljoin, urlparse
import random
import time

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

def scrape_product(url):
    print(f"[DEBUG] Scraping başlıyor: {url}")
    
    # 403 hatası için özel kontrol
    if "bershka.com" in url:
        print(f"[DEBUG] Bershka sitesi tespit edildi - özel işlem")
        return {
            "id": str(uuid.uuid4()),
            "url": url,
            "name": "BERSHKA ÜRÜNÜ (Bot koruması)",
            "price": "Fiyat bilgisi için siteyi ziyaret edin",
            "image": None,
            "brand": "Bershka",
            "sizes": []
        }
    
    try:
        # Daha güçlü header'lar
        headers = {
            "User-Agent": get_random_user_agent(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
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
        }
        
        # Önce ana sayfaya git (bot korumasını atlatmak için)
        try:
            parsed_url = urlparse(url)
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            print(f"[DEBUG] Ana sayfa kontrol ediliyor: {base_url}")
            
            base_response = requests.get(base_url, headers=headers, timeout=10)
            time.sleep(1)  # Kısa bekleme
        except Exception as e:
            print(f"[DEBUG] Ana sayfa hatası (devam ediliyor): {e}")
        
        # Şimdi ürün sayfasına git
        response = requests.get(url, headers=headers, timeout=20)
        
        # 403 hatası durumunda alternatif yöntem dene
        if response.status_code == 403:
            print(f"[DEBUG] 403 hatası, alternatif yöntem deneniyor...")
            
            # Farklı header'lar dene
            alt_headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate",
                "Connection": "keep-alive",
                "Referer": "https://www.google.com/",
            }
            
            response = requests.get(url, headers=alt_headers, timeout=20)
            
            if response.status_code == 403:
                print(f"[HATA] 403 hatası devam ediyor: {url}")
                # Basit bir ürün objesi döndür
                return {
                    "id": str(uuid.uuid4()),
                    "url": url,
                    "name": "Erişim engellendi",
                    "price": "Fiyat bulunamadı",
                    "image": None,
                    "brand": "Bilinmiyor",
                    "sizes": []
                }
        
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Başlık
        title = None
        try:
            # H1 etiketlerini dene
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
                # Temizle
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
            # Tüm img etiketlerini kontrol et
            img_tags = soup.find_all('img')
            for img in img_tags:
                src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
                if src:
                    # URL'yi düzelt
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        src = urljoin(url, src)
                    elif not src.startswith('http'):
                        src = urljoin(url, src)
                    
                    # Geçerli resim uzantısı kontrol et
                    if any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                        image = src
                        break
                        
        except Exception as e:
            print(f"[HATA] Görsel çekilemedi: {e}")
            image = None

        # Fiyat
        price = None
        try:
            # Fiyat için regex kullan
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