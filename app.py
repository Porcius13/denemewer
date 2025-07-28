from flask import Flask, render_template_string, request, redirect, url_for
import uuid
import asyncio
import os
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
import re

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
    print(f"[DEBUG] Scraping başlıyor: {url}", flush=True)
    browser = None
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            # Daha kapsamlı headers
            await page.set_extra_http_headers({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
                "Referer": "https://www.google.com/",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Sec-Fetch-User": "?1",
                "Cache-Control": "max-age=0",
                "DNT": "1"
            })
            
            # Marka tespiti
            brand = "Bilinmiyor"
            for brand_domain, brand_name in BRANDS:
                if brand_domain in url.lower():
                    brand = brand_name
                    break
            
            try:
                # Önce ana sayfaya git
                base_url = url.split('/')[0] + '//' + url.split('/')[2]
                await page.goto(base_url, wait_until="domcontentloaded", timeout=15000)
                await page.wait_for_timeout(1000)
                
                # Sonra ürün sayfasına git
                await page.goto(url, wait_until="networkidle", timeout=20000)
                await page.wait_for_timeout(2000)
                
            except PlaywrightTimeoutError as e:
                print(f"[HATA] Timeout: {e}")
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            except Exception as e:
                print(f"[HATA] Sayfa yükleme: {e}")
                return {"error": f"Sayfa yüklenemedi: {str(e)}", "url": url}
            
            # Başlık çekme
            title = None
            try:
                # Farklı başlık seçicileri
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
                            title = await page.title()
                        else:
                            title_element = await page.locator(selector).first
                            title = await title_element.text_content()
                        
                        if title and title.strip():
                            title = title.strip().upper()
                            title = re.sub(r'[^\w\s\-\.]', '', title)
                            title = re.sub(r'\s+', ' ', title).strip()
                            break
                    except:
                        continue
                
                if not title or not title.strip():
                    title = "Başlık bulunamadı"
                    
            except Exception as e:
                print(f"[HATA] Başlık çekilemedi: {e}")
                title = "Başlık bulunamadı"
            
            # Görsel çekme
            image = None
            try:
                # Farklı görsel seçicileri
                image_selectors = [
                    'img[data-testid="product-detail-image"]',
                    'img.product-image',
                    'img.product-gallery-image',
                    'img.main-image',
                    'img[src*=".jpg"]',
                    'img[src*=".jpeg"]',
                    'img[src*=".webp"]',
                    'img[src*=".png"]'
                ]
                
                for selector in image_selectors:
                    try:
                        await page.wait_for_selector(selector, timeout=10000)
                        img_element = await page.locator(selector).first
                        image = await img_element.get_attribute('src')
                        
                        if image:
                            if image.startswith('//'):
                                image = 'https:' + image
                            elif image.startswith('/'):
                                image = url.split('/')[0] + '//' + url.split('/')[2] + image
                            break
                    except:
                        continue
                
                # Eğer hala görsel bulunamadıysa, tüm img etiketlerini tara
                if not image:
                    img_elements = await page.locator('img').all()
                    for img in img_elements:
                        try:
                            src = await img.get_attribute('src')
                            if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                if src.startswith('//'):
                                    image = 'https:' + src
                                elif src.startswith('/'):
                                    image = url.split('/')[0] + '//' + url.split('/')[2] + src
                                else:
                                    image = src
                                break
                        except:
                            continue
                            
            except Exception as e:
                print(f"[HATA] Görsel çekilemedi: {e}")
                image = None
            
            # Fiyat çekme
            price = None
            try:
                # Farklı fiyat seçicileri
                price_selectors = [
                    'span[data-testid="product-price-amount"]',
                    'span.price',
                    'span.product-price',
                    'span.sale-price',
                    'span.current-price',
                    '.price',
                    '.product-price',
                    '.sale-price',
                    '.current-price'
                ]
                
                for selector in price_selectors:
                    try:
                        price_elements = await page.locator(selector).all()
                        for price_element in price_elements:
                            price_text = await price_element.text_content()
                            if price_text and ('₺' in price_text or 'TL' in price_text):
                                price = price_text.strip()
                                break
                        if price:
                            break
                    except:
                        continue
                
                # Eğer hala fiyat bulunamadıysa, tüm sayfa metninde ara
                if not price:
                    page_content = await page.content()
                    price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                    match = price_pattern.search(page_content)
                    if match:
                        price = match.group(1)
                
                if not price:
                    price = "Fiyat bulunamadı"
                    
            except Exception as e:
                print(f"[HATA] Fiyat çekilemedi: {e}")
                price = "Fiyat bulunamadı"
            
            print(f"[DEBUG] Scraping başarılı: {url}", flush=True)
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
        print(f"[HATA] Genel hata: {e}")
        return {"error": f"Hata: {str(e)}", "url": url}
    finally:
        if browser:
            await browser.close()

@app.route("/", methods=["GET", "POST"])
def index():
    error = None
    if request.method == "POST":
        product_url = request.form.get("product_url")
        if product_url:
            try:
                product = asyncio.run(scrape_product(product_url))
                if product and "error" not in product:
                    products.append(product)
                elif product and "error" in product:
                    error = product["error"]
            except Exception as e:
                error = f"Ürün eklenirken hata oluştu: {str(e)}"
        return redirect(url_for("index"))
    
    return render_template_string(TEMPLATE, products=products, error=error)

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