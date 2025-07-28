import uuid
import re
import requests
import os
from bs4 import BeautifulSoup
from flask import Flask, render_template_string, request, redirect, url_for
from urllib.parse import urljoin, urlparse
import random
import time
import json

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
    print(f"[DEBUG] Scraping başlıyor: {url}", flush=True)
    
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
            print(f"[DEBUG] Deneme {attempt + 1}/3", flush=True)
            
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
                
                # 1. JSON-LD'dan çek
                json_data = extract_from_json_ld(soup)
                if json_data and json_data.get('name'):
                    title = json_data['name'].upper()
                    price = json_data.get('price', 'Fiyat bulunamadı')
                    image = json_data.get('image', '')
                    print(f"[DEBUG] JSON-LD'dan çekildi: {title}", flush=True)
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
                    print(f"[DEBUG] Meta tag'lerden çekildi: {title}", flush=True)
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
                        title = re.sub(r'[^\w\s\-\.]', '', title)
                        title = re.sub(r'\s+', ' ', title).strip()
                    else:
                        title = "Başlık bulunamadı"
                        
                except Exception as e:
                    print(f"[HATA] Başlık çekilemedi: {e}", flush=True)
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
                    print(f"[HATA] Görsel çekilemedi: {e}", flush=True)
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
                    print(f"[HATA] Fiyat çekilemedi: {e}", flush=True)
                    price = "Fiyat bulunamadı"

                print(f"[DEBUG] HTML'den çekildi: {title}", flush=True)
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
                print(f"[DEBUG] 403 hatası - deneme {attempt + 1}", flush=True)
                time.sleep(2)
                continue
            else:
                print(f"[DEBUG] HTTP {response.status_code} hatası", flush=True)
                break
                
        except Exception as e:
            print(f"[HATA] Deneme {attempt + 1} başarısız: {e}", flush=True)
            time.sleep(2)
            continue
    
    # Tüm denemeler başarısız
    print(f"[HATA] Tüm denemeler başarısız: {url}", flush=True)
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
    return render_template_string(TEMPLATE, products=products)

@app.route("/delete/<id>", methods=["POST"])
def delete_product(id):
    global products
    products = [p for p in products if p.get("id") != id]
    return redirect(url_for("index"))

@app.errorhandler(405)
def method_not_allowed(e):
    return redirect(url_for("index"))

TEMPLATE = '''<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>Kataloggia - Ürün Toplayıcı</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { 
            font-family: 'Montserrat', 'Segoe UI', Arial, sans-serif; 
            background: #111; 
            margin: 0; 
        }
        .container { 
            max-width: 1200px; 
            margin: 40px auto; 
            background: #eae6e1; 
            border-radius: 0; 
            box-shadow: none; 
            padding: 0; 
        }
        h1 { 
            text-align: center; 
            font-size: 2.3em; 
            font-weight: 800; 
            letter-spacing: 1px; 
            margin: 36px 0 32px 0; 
        }
        form { 
            display: flex; 
            gap: 12px; 
            margin: 0 auto 40px auto; 
            max-width: 700px; 
        }
        input[type=url] { 
            flex: 1; 
            padding: 14px; 
            border: 1.5px solid #d0d6e1; 
            border-radius: 8px; 
            font-size: 1.1em; 
        }
        button { 
            padding: 14px 28px; 
            border: none; 
            background: #222; 
            color: #fff; 
            border-radius: 8px; 
            font-size: 1.1em; 
            font-weight: 600; 
            cursor: pointer; 
            transition: background 0.2s; 
        }
        button:hover { 
            background: #444; 
        }
        .products { 
            display: grid; 
            grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); 
            gap: 48px 36px; 
            justify-content: center; 
            padding: 0 24px 48px 24px; 
        }
        .card {
            background: #23272f;
            border-radius: 12px;
            box-shadow: 0 4px 24px #0006;
            display: flex;
            flex-direction: column;
            align-items: flex-start;
            position: relative;
            min-height: 420px;
            padding: 0 0 0 0;
            overflow: hidden;
        }
        .card .name, .card .brand, .card .price {
            color: #fff;
            width: 100%;
            overflow: hidden;
            text-overflow: ellipsis;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            white-space: normal;
            box-sizing: border-box;
        }
        .card .brand {
            color: #b0b8c1;
        }
        .card .price {
            color: #6ee7b7;
        }
        .imgbox {
            width: 100%;
            height: 320px;
            background: #f3f3f3;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 0;
            border-bottom: 2px solid #eae6e1;
        }
        .card img {
            max-width: 95%;
            max-height: 95%;
            object-fit: contain;
            background: #eee;
        }
        .card .noimg {
            width: 100%;
            height: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #b00;
            font-size: 1.05em;
            font-weight: 500;
        }
        .card-content {
            width: 100%;
            padding: 22px 18px 18px 18px;
            display: flex;
            flex-direction: column;
            align-items: flex-start;
        }
        .card .name {
            font-weight: 700;
            font-size: 1.13em;
            margin-bottom: 8px;
            text-align: left;
            color: #f7e9b0;
            letter-spacing: 0.2px;
            text-transform: uppercase;
            font-family: 'Montserrat', Arial, sans-serif;
        }
        .card .brand {
            font-size: 0.98em;
            color: #888;
            margin-bottom: 10px;
            text-align: left;
            font-weight: 500;
            letter-spacing: 0.1em;
        }
        .card .price {
            color: #1a8917;
            font-size: 1.18em;
            font-weight: 800;
            margin-bottom: 18px;
            text-align: left;
            letter-spacing: 0.12em;
        }
        .card .actions {
            margin-top: 8px;
            width: 100%;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .card .actions a {
            background: #fff;
            color: #0077cc;
            text-decoration: none;
            font-size: 1.05em;
            border-radius: 7px;
            padding: 7px 18px;
            font-weight: 700;
            border: 1.5px solid #e3f0ff;
            transition: background 0.18s, color 0.18s;
        }
        .card .actions a:hover {
            background: #0077cc;
            color: #fff;
        }
        .card form { 
            margin: 0; 
        }
        .card button {
            background: #e74c3c;
            color: #fff;
            border: none;
            border-radius: 7px;
            padding: 7px 18px;
            font-size: 1.05em;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.18s;
        }
        .card button:hover {
            background: #c0392b;
        }
        @media (max-width: 900px) {
            .products { 
                grid-template-columns: 1fr; 
            }
            .container { 
                padding: 0; 
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Kataloggia</h1>
        <form method="post" autocomplete="off">
            <input type="url" name="product_url" placeholder="Ürün URL'si (örn. Zara, Mango, Bershka)" required>
            <button type="submit">Ekle</button>
        </form>
        <div class="products">
            {% for p in products %}
            <div class="card">
                <div class="imgbox">
                    {% if p.image %}
                        <img src="{{ p.image|replace('&amp;', '&') }}" alt="Görsel" onerror="this.style.display='none';this.nextElementSibling.style.display='flex';">
                        <div class="noimg" style="display:none;">Görsel bulunamadı</div>
                    {% else %}
                        <div class="noimg">Görsel bulunamadı</div>
                    {% endif %}
                </div>
                <div class="card-content">
                    <div class="name">{{ p.name }}</div>
                    <div class="brand">{{ p.brand }}</div>
                    <div class="price">{{ p.price }}</div>
                    <div class="actions">
                        <a href="{{ p.url }}" target="_blank">Orijinal Link</a>
                        <form method="post" action="{{ url_for('delete_product', id=p.id) }}" style="display:inline;">
                            <button type="submit">Sil</button>
                        </form>
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>
    </div>
</body>
</html>'''

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))