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

# File to store dynamically added brands
BRANDS_FILE = "dynamic_brands.json"

# Site-specific scraping configurations
SITE_CONFIGS = {
    "ltbjeans.com": {
        "image_selectors": [
            "img[src*='ltbjeans-hybris-p1.mncdn.com']",
            "img[alt*='Regular Askılı']",
            "img[title*='Regular Askılı']"
        ],
        "price_selectors": [
            "span.dis__new--price",
            ".dis__new--price"
        ],
        "old_price_selectors": [
            "span.dis__old--price",
            ".dis__old--price"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "koton.com": {
        "image_selectors": [
            "img.lg-object.lg-image",
            "img[src*='ktnimg2.mncdn.com']",
            "img[class*='lg-image']"
        ],
        "price_selectors": [
            "pz-price[rendered='true']",
            "pz-price"
        ],
        "old_price_selectors": [],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "defacto.com.tr": {
        "image_selectors": [
            "img.product-image",
            "img[class*='product-image']",
            "img[src*='defacto']"
        ],
        "price_selectors": [
            "div.base-price.campaing-base-price",
            ".campaing-base-price",
            "div.base-price span"
        ],
        "old_price_selectors": [
            "div.base-price.lined-base-price",
            ".lined-base-price"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "mavi.com": {
        "image_selectors": [
            "img[src*='sky-static.mavi.com']",
            "img[src*='mavi.com']",
            "img[alt*='LONDON']"
        ],
        "price_selectors": [
            "span.price",
            ".price",
            "span.nodiscount-price",
            ".nodiscount-price"
        ],
        "old_price_selectors": [],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "pullandbear.com": {
        "image_selectors": [
            "img#image",
            "img[alt*='SpongeBob']",
            "img[src*='static.pullandbear.net']",
            "img[src*='pullandbear.net/assets']"
        ],
        "price_selectors": [
            "span.number",
            ".number",
            "span.number:first-of-type"
        ],
        "old_price_selectors": [
            "span.number",
            ".number",
            "span.number:last-of-type"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "bershka.com": {
        "image_selectors": [
            "img[data-qa-anchor='pdpMainImage']",
            "img[src*='static.bershka.net']",
            "img.image-item"
        ],
        "price_selectors": [
            "span.current-price-elem--discounted",
            ".current-price-elem--discounted",
            "span[data-qa-anchor='productItemDiscount']"
        ],
        "old_price_selectors": [
            "s.old-price-elem",
            ".old-price-elem",
            "s[data-qa-anchor='productItemPrice']"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "shop.mango.com": {
        "image_selectors": [
            "img.ImageGridItem_image__VVZxr",
            "img[src*='shop.mango.com/assets']",
            "img[alt*='Cepli keten gömlek']",
            "img[srcset*='shop.mango.com/assets']",
            "img[decoding='async']",
            "img[data-nimg='1']",
            "img[style*='color:transparent']"
        ],
        "price_selectors": [
            "span.SinglePrice_finalPrice__XBL1k",
            ".SinglePrice_finalPrice__XBL1k",
            "span.SinglePrice_center__TMNty.texts_bodyM__Y2ZHT.SinglePrice_finalPrice__XBL1k",
            "span[class*='SinglePrice_finalPrice']",
            "span[class*='finalPrice']"
        ],
        "old_price_selectors": [
            "span.SinglePrice_crossed__mUCG8",
            ".SinglePrice_crossed__mUCG8",
            "span.SinglePrice_crossed__mUCG8.SinglePrice_center__TMNty.texts_bodyM__Y2ZHT",
            "span[class*='SinglePrice_crossed']",
            "span[class*='crossed']"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name",
            "h1",
            "title",
            "h1[class*='product']",
            "h1[class*='title']"
        ]
    },
    "stradivarius.com": {
        "image_selectors": [
            "img.product-image",
            "img[class*='product-image']",
            "img[src*='stradivarius']"
        ],
        "price_selectors": [
            "span.price",
            ".price"
        ],
        "old_price_selectors": [
            "span.old-price",
            ".old-price"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "kaft.com": {
        "image_selectors": [
            "img.product-image",
            "img[class*='product-image']",
            "img[src*='kaft']"
        ],
        "price_selectors": [
            "span.current",
            ".current",
            "span.price"
        ],
        "old_price_selectors": [],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "wwfmarket.com": {
        "image_selectors": [
            "img.product__media",
            "img[src*='wwfmarket.com/cdn']",
            "img[alt*='Bozayı']"
        ],
        "price_selectors": [
            "span.price-item--sale",
            ".price-item--sale"
        ],
        "old_price_selectors": [
            "span.price-item--regular",
            ".price-item--regular"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "lufian.com": {
        "image_selectors": [
            "img[src*='witcdn.lufian.com']",
            "img[alt*='Marcus Modern']",
            "img[data-toggle='zoom-image']"
        ],
        "price_selectors": [
            "div.text-danger.cart-discount",
            ".cart-discount"
        ],
        "old_price_selectors": [
            "span.product-price",
            ".product-price"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "sneaksup.com": {
        "image_selectors": [
            "img.detail-image",
            "img[src*='img-sneaksupincommerce.mncdn.com']",
            "img[alt*='Nike Dunk']"
        ],
        "price_selectors": [
            "span.detail-price.font-weight-bold",
            ".detail-price.font-weight-bold"
        ],
        "old_price_selectors": [
            "s.detail-price.detail-old-price",
            ".detail-old-price"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name"
        ]
    },
    "consumer.huawei.com": {
        "image_selectors": [
            "img.swiper-lazy.pix-aem-image-center",
            "img[src*='/dam/content/dam/huawei-cbg-site']",
            "img[alt*='HUAWEI MatePad Pro']",
            "img[class*='pix-aem-image-center']",
            "img[data-v-9c9f91a6]"
        ],
        "price_selectors": [
            "p.opt-price",
            ".opt-price",
            "p[data-v-41bd0b27]",
            "p[class*='opt-price']",
            "p[data-v-ac9ebe2c-s]",
            "span.price",
            ".price",
            "div.price",
            "span[class*='price']",
            "div[class*='price']",
            "span[class*='opt-price']",
            "p[class*='price']"
        ],
        "old_price_selectors": [],
        "title_selectors": [
            "h2[data-v-5b98c9ea]",
            "h2[title*='HUAWEI']",
            "h2[data-v-5b98c9ea][title]",
            "h2",
            "h1.product-name",
            "h1.product-title",
            ".product-name",
            "h1",
            "title"
        ]
    },
    "zara.com": {
        "image_selectors": [
            "img[data-testid='product-detail-image']",
            "img[class*='product-image']",
            "img[class*='main-image']",
            "img[src*='zara']"
        ],
        "price_selectors": [
            "span.money-amount__main",
            ".money-amount__main",
            "span[class*='money-amount']",
            "span[class*='price']",
            ".price"
        ],
        "old_price_selectors": [
            "span.money-amount__main",
            ".money-amount__main"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name",
            "h1"
        ]
    },
    "lesbenjamins.com": {
        "image_selectors": [
            "img.pswp__img",
            "img[class*='pswp__img']",
            "img[src*='lesbenjamins.com/cdn/shop/files']",
            "img[alt*='Les Benjamins']",
            "img[fetchpriority='high']",
            "img.image__img"
        ],
        "price_selectors": [
            "span.money",
            ".money",
            "span[class*='money']"
        ],
        "old_price_selectors": [
            "s[data-compare-price] span.money",
            "s span.money",
            "span.money"
        ],
        "title_selectors": [
            "h1.product-name",
            "h1.product-title",
            ".product-name",
            "h1"
        ]
    }
}

def get_site_config(url):
    """URL'den site konfigürasyonunu al"""
    for domain, config in SITE_CONFIGS.items():
        if domain in url:
            return config
    return None

async def extract_with_site_config(page, url, site_config):
    """Site-specific konfigürasyon kullanarak veri çek"""
    title = None
    price = None
    old_price = None
    image = None
    
    try:
        # Başlık çekme
        if site_config and 'title_selectors' in site_config:
            for selector in site_config['title_selectors']:
                try:
                    title_element = await page.query_selector(selector)
                    if title_element:
                        title = await title_element.text_content()
                        if title and title.strip():
                            title = title.strip().upper()
                            title = re.sub(r'[^\w\s\-\.]', '', title)
                            title = re.sub(r'\s+', ' ', title).strip()
                            print(f"[DEBUG] Site-specific başlık bulundu: {title}")
                            break
                except Exception as e:
                    print(f"[DEBUG] Title selector hatası {selector}: {e}")
                    continue
        
        # Fiyat çekme - Hem current hem old price için aynı selector kullanılıyorsa
        if site_config and 'price_selectors' in site_config:
            all_prices = []
            
            # Mavi.com için özel fiyat çıkarma mantığı
            if "mavi.com" in url:
                print(f"[DEBUG] Mavi.com için özel fiyat çıkarma başlıyor")
                try:
                    # Önce span.price elementlerini bul
                    price_elements = await page.query_selector_all("span.price")
                    nodiscount_elements = await page.query_selector_all("span.nodiscount-price")
                    
                    # span.price elementlerini işle (indirimli fiyatlar)
                    for element in price_elements:
                        price_text = await element.text_content()
                        if price_text and price_text.strip():
                            price_text = price_text.strip()
                            clean_price = re.sub(r'[^\d,\.]', '', price_text)
                            clean_price = clean_price.replace(',', '.')
                            
                            if re.match(r'^\d+\.?\d*$', clean_price):
                                price_num = float(clean_price)
                                all_prices.append({
                                    'value': price_num,
                                    'text': price_text,
                                    'element': element,
                                    'type': 'current'
                                })
                    
                    # span.nodiscount-price elementlerini işle (eski fiyatlar)
                    for element in nodiscount_elements:
                        price_text = await element.text_content()
                        if price_text and price_text.strip():
                            price_text = price_text.strip()
                            clean_price = re.sub(r'[^\d,\.]', '', price_text)
                            clean_price = clean_price.replace(',', '.')
                            
                            if re.match(r'^\d+\.?\d*$', clean_price):
                                price_num = float(clean_price)
                                all_prices.append({
                                    'value': price_num,
                                    'text': price_text,
                                    'element': element,
                                    'type': 'old'
                                })
                    
                    # Fiyatları ayır
                    current_prices = [p for p in all_prices if p['type'] == 'current']
                    old_prices = [p for p in all_prices if p['type'] == 'old']
                    
                    # Current price seç (en düşük indirimli fiyat)
                    if current_prices:
                        current_prices.sort(key=lambda x: x['value'])
                        current_price = current_prices[0]
                        price_num = current_price['value']
                        
                        if price_num >= 1000:
                            price = f"{price_num:,.2f} TL".replace(',', 'X').replace('.', ',').replace('X', '.')
                        else:
                            price = f"{price_num:.2f} TL".replace('.', ',')
                        print(f"[DEBUG] Mavi.com current fiyat bulundu: {price}")
                    
                    # Old price seç (en yüksek eski fiyat)
                    if old_prices:
                        old_prices.sort(key=lambda x: x['value'], reverse=True)
                        old_price_data = old_prices[0]
                        old_price_num = old_price_data['value']
                        
                        if old_price_num >= 1000:
                            old_price = f"{old_price_num:,.2f} TL".replace(',', 'X').replace('.', ',').replace('X', '.')
                        else:
                            old_price = f"{old_price_num:.2f} TL".replace('.', ',')
                        print(f"[DEBUG] Mavi.com old fiyat bulundu: {old_price}")
                
                except Exception as e:
                    print(f"[DEBUG] Mavi.com özel fiyat çıkarma hatası: {e}")
            
            # Les Benjamins için özel fiyat çıkarma mantığı
            elif "lesbenjamins.com" in url:
                print(f"[DEBUG] Les Benjamins için özel fiyat çıkarma başlıyor")
                try:
                    # Önce span.money elementlerini bul (hem current hem old price için)
                    money_elements = await page.query_selector_all("span.money")
                    s_elements = await page.query_selector_all("s[data-compare-price] span.money")
                    
                    # span.money elementlerini işle (current price)
                    for element in money_elements:
                        price_text = await element.text_content()
                        if price_text and price_text.strip():
                            price_text = price_text.strip()
                            clean_price = re.sub(r'[^\d,\.]', '', price_text)
                            clean_price = clean_price.replace(',', '.')
                            
                            if re.match(r'^\d+\.?\d*$', clean_price):
                                price_num = float(clean_price)
                                all_prices.append({
                                    'value': price_num,
                                    'text': price_text,
                                    'element': element,
                                    'type': 'current'
                                })
                    
                    # s[data-compare-price] span.money elementlerini işle (old price)
                    for element in s_elements:
                        price_text = await element.text_content()
                        if price_text and price_text.strip():
                            price_text = price_text.strip()
                            clean_price = re.sub(r'[^\d,\.]', '', price_text)
                            clean_price = clean_price.replace(',', '.')
                            
                            if re.match(r'^\d+\.?\d*$', clean_price):
                                price_num = float(clean_price)
                                all_prices.append({
                                    'value': price_num,
                                    'text': price_text,
                                    'element': element,
                                    'type': 'old'
                                })
                    
                    # Fiyatları ayır
                    current_prices = [p for p in all_prices if p['type'] == 'current']
                    old_prices = [p for p in all_prices if p['type'] == 'old']
                    
                    # Current price seç (en düşük fiyat)
                    if current_prices:
                        current_prices.sort(key=lambda x: x['value'])
                        current_price = current_prices[0]
                        price_num = current_price['value']
                        
                        if price_num >= 1000:
                            price = f"{price_num:,.2f} TL".replace(',', 'X').replace('.', ',').replace('X', '.')
                        else:
                            price = f"{price_num:.2f} TL".replace('.', ',')
                        print(f"[DEBUG] Les Benjamins current fiyat bulundu: {price}")
                    
                    # Old price seç (en yüksek eski fiyat)
                    if old_prices:
                        old_prices.sort(key=lambda x: x['value'], reverse=True)
                        old_price_data = old_prices[0]
                        old_price_num = old_price_data['value']
                        
                        if old_price_num >= 1000:
                            old_price = f"{old_price_num:,.2f} TL".replace(',', 'X').replace('.', ',').replace('X', '.')
                        else:
                            old_price = f"{old_price_num:.2f} TL".replace('.', ',')
                        print(f"[DEBUG] Les Benjamins eski fiyat bulundu: {old_price}")
                
                except Exception as e:
                    print(f"[DEBUG] Les Benjamins özel fiyat çıkarma hatası: {e}")
            
            else:
                # Diğer siteler için genel yaklaşım
                # Tüm fiyat elementlerini topla
                for selector in site_config['price_selectors']:
                    try:
                        price_elements = await page.query_selector_all(selector)
                        for element in price_elements:
                            price_text = await element.text_content()
                            if price_text and price_text.strip():
                                # Fiyat temizleme
                                price_text = price_text.strip()
                                # Sayısal değerleri koru, virgül ve nokta işaretlerini koru
                                clean_price = re.sub(r'[^\d,\.]', '', price_text)
                                clean_price = clean_price.replace(',', '.')
                                
                                # Sayısal değer kontrolü
                                if re.match(r'^\d+\.?\d*$', clean_price):
                                    price_num = float(clean_price)
                                    all_prices.append({
                                        'value': price_num,
                                        'text': price_text,
                                        'element': element
                                    })
                    except Exception as e:
                        print(f"[DEBUG] Price selector hatası {selector}: {e}")
                        continue
                
                # Fiyatları sırala (en düşükten en yükseğe)
                all_prices.sort(key=lambda x: x['value'])
                
                if all_prices:
                    # En düşük fiyatı current price olarak al (indirimli fiyat genelde daha düşük)
                    current_price = all_prices[0]
                    price_num = current_price['value']
                    
                    # TL formatına çevir
                    if price_num >= 1000:
                        price = f"{price_num:,.2f} TL".replace(',', 'X').replace('.', ',').replace('X', '.')
                    else:
                        price = f"{price_num:.2f} TL".replace('.', ',')
                    print(f"[DEBUG] Site-specific current fiyat bulundu: {price}")
                    
                    # Eğer birden fazla fiyat varsa, en yüksek olanı old price olarak al
                    if len(all_prices) > 1:
                        old_price_data = all_prices[-1]
                        old_price_num = old_price_data['value']
                        
                        # TL formatına çevir
                        if old_price_num >= 1000:
                            old_price = f"{old_price_num:,.2f} TL".replace(',', 'X').replace('.', ',').replace('X', '.')
                        else:
                            old_price = f"{old_price_num:.2f} TL".replace('.', ',')
                        print(f"[DEBUG] Site-specific old fiyat bulundu: {old_price}")
        
        # Eski fiyat çekme (sadece ayrı selector'lar varsa)
        if site_config and 'old_price_selectors' in site_config and site_config['old_price_selectors']:
            for selector in site_config['old_price_selectors']:
                try:
                    old_price_element = await page.query_selector(selector)
                    if old_price_element:
                        old_price_text = await old_price_element.text_content()
                        if old_price_text and old_price_text.strip():
                            # Fiyat temizleme ve TL ekleme
                            old_price_text = old_price_text.strip()
                            old_price_text = re.sub(r'[^\d,\.]', '', old_price_text)
                            old_price_text = old_price_text.replace(',', '.')
                            
                            # Sayısal değer kontrolü
                            if re.match(r'^\d+\.?\d*$', old_price_text):
                                old_price_num = float(old_price_text)
                                # TL formatına çevir
                                if old_price_num >= 1000:
                                    old_price = f"{old_price_num:,.2f} TL".replace(',', 'X').replace('.', ',').replace('X', '.')
                                else:
                                    old_price = f"{old_price_num:.2f} TL".replace('.', ',')
                                print(f"[DEBUG] Site-specific eski fiyat bulundu: {old_price}")
                                break
                except Exception as e:
                    print(f"[DEBUG] Old price selector hatası {selector}: {e}")
                    continue
        
        # Görsel çekme
        if site_config and 'image_selectors' in site_config:
            for selector in site_config['image_selectors']:
                try:
                    img_element = await page.query_selector(selector)
                    if img_element:
                        # Önce srcset'i kontrol et (daha yüksek kalite için)
                        srcset = await img_element.get_attribute('srcset')
                        src = await img_element.get_attribute('src')
                        
                        # Les Benjamins için özel görsel işleme
                        if "lesbenjamins.com" in url:
                            # Les Benjamins için özel srcset işleme
                            if srcset:
                                # Les Benjamins srcset formatı: "url1 100w, url2 200w, ..."
                                srcset_parts = srcset.split(',')
                                highest_res = None
                                max_width = 0
                                
                                for part in srcset_parts:
                                    part = part.strip()
                                    if ' ' in part:
                                        url_part, size_part = part.rsplit(' ', 1)
                                        if 'w' in size_part:
                                            try:
                                                width = int(size_part.replace('w', ''))
                                                if width > max_width:
                                                    max_width = width
                                                    highest_res = url_part.strip()
                                            except ValueError:
                                                continue
                                
                                if highest_res:
                                    src = highest_res
                                    print(f"[DEBUG] Les Benjamins srcset'ten en yüksek kaliteli görsel seçildi: {src}")
                            
                            # Les Benjamins için özel src kontrolü
                            if src and 'lesbenjamins.com/cdn/shop/files' in src:
                                # Logo değil, ürün görseli olduğundan emin ol
                                if 'Logo' not in src and 'logo' not in src.lower():
                                    print(f"[DEBUG] Les Benjamins ürün görseli bulundu: {src}")
                                else:
                                    print(f"[DEBUG] Les Benjamins logo tespit edildi, atlanıyor: {src}")
                                    continue
                        else:
                            # Diğer siteler için genel srcset işleme
                            if srcset:
                                srcset_parts = srcset.split(',')
                                highest_res = None
                                max_width = 0
                                
                                for part in srcset_parts:
                                    part = part.strip()
                                    if ' ' in part:
                                        url_part, size_part = part.rsplit(' ', 1)
                                        if 'w' in size_part:
                                            width = int(size_part.replace('w', ''))
                                            if width > max_width:
                                                max_width = width
                                                highest_res = url_part.strip()
                                
                                if highest_res:
                                    src = highest_res
                        
                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                            # Relative URL'yi absolute yap
                            if src.startswith('//'):
                                src = 'https:' + src
                            elif src.startswith('/'):
                                from urllib.parse import urlparse
                                parsed = urlparse(url)
                                src = f"{parsed.scheme}://{parsed.netloc}{src}"
                            
                            # Les Benjamins için URL optimizasyonu
                            if "lesbenjamins.com" in url and 'width=' in src:
                                # width parametresini daha yüksek değerle değiştir
                                src = re.sub(r'width=\d+', 'width=1400', src)
                                print(f"[DEBUG] Les Benjamins görsel URL'si optimize edildi: {src}")
                            elif 'w=' in src and 'h=' in src:
                                # Diğer siteler için boyut parametrelerini optimize et
                                src = re.sub(r'w=\d+', 'w=800', src)
                                src = re.sub(r'h=\d+', 'h=1200', src)
                            
                            image = src
                            print(f"[DEBUG] Site-specific görsel bulundu: {image}")
                            break
                except Exception as e:
                    print(f"[DEBUG] Image selector hatası {selector}: {e}")
                    continue
    
    except Exception as e:
        print(f"[HATA] Site-specific extraction hatası: {e}")
    
    return title, price, old_price, image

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

def extract_domain_from_url(url):
    """URL'den domain çıkar"""
    from urllib.parse import urlparse
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        # www. prefix'ini kaldır
        if domain.startswith('www.'):
            domain = domain[4:]
        return domain
    except:
        return None

def load_dynamic_brands():
    """Dinamik olarak eklenen markaları yükle"""
    try:
        if os.path.exists(BRANDS_FILE):
            with open(BRANDS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"[HATA] Dinamik markalar yüklenemedi: {e}")
    return []

def save_dynamic_brands(brands):
    """Dinamik markaları kaydet"""
    try:
        with open(BRANDS_FILE, 'w', encoding='utf-8') as f:
            json.dump(brands, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[HATA] Dinamik markalar kaydedilemedi: {e}")

def add_brand_automatically(domain):
    """Yeni markayı otomatik olarak ekle"""
    if not domain:
        return None
    
    # Domain'den marka adını oluştur
    brand_name = domain.split('.')[0].title()
    
    # Özel durumlar için düzeltmeler
    brand_mappings = {
        'kaft': 'Kaft',
        'mavi': 'Mavi',
        'zara': 'Zara',
        'mango': 'Mango',
        'bershka': 'Bershka',
        'pullandbear': 'Pull&Bear',
        'boyner': 'Boyner',
        'catiuniform': 'Çatı Uniform',
        'ontrailstore': 'Ontrail Store',
        'wwfmarket': 'WWF Market',
        'superstep': 'Superstep',
        'kigili': 'Kigili',
        'jackjones': 'Jack & Jones',
        'selected': 'Selected',
        'vakko': 'Vakko',
        'beymen': 'Beymen',
        'neta-porter': 'Net-a-Porter',
        'farfetch': 'Farfetch',
        'asos': 'ASOS',
        'zalando': 'Zalando',
        'uniqlo': 'Uniqlo',
        'gap': 'Gap',
        'oldnavy': 'Old Navy',
        'bananarepublic': 'Banana Republic',
        'tommyhilfiger': 'Tommy Hilfiger',
        'calvinklein': 'Calvin Klein',
        'levis': 'Levi\'s'
    }
    
    # Özel mapping varsa kullan
    if domain.split('.')[0].lower() in brand_mappings:
        brand_name = brand_mappings[domain.split('.')[0].lower()]
    
    # Dinamik markaları yükle
    dynamic_brands = load_dynamic_brands()
    
    # Marka zaten var mı kontrol et
    for existing_domain, existing_name in dynamic_brands:
        if existing_domain == domain:
            return existing_name
    
    # Yeni markayı ekle
    new_brand = (domain, brand_name)
    dynamic_brands.append(new_brand)
    save_dynamic_brands(dynamic_brands)
    
    print(f"[YENİ MARKA] Otomatik olarak eklendi: {domain} -> {brand_name}")
    return brand_name

def detect_brand_from_url(url):
    """URL'den marka tespit et"""
    domain = extract_domain_from_url(url)
    if not domain:
        return "Bilinmiyor"
    
    # Önce sabit BRANDS listesinde ara
    for brand_domain, brand_name in BRANDS:
        if brand_domain in domain:
            return brand_name
    
    # Dinamik markalarda ara
    dynamic_brands = load_dynamic_brands()
    for brand_domain, brand_name in dynamic_brands:
        if brand_domain in domain:
            return brand_name
    
    # Marka bulunamadı, otomatik ekle
    new_brand_name = add_brand_automatically(domain)
    if new_brand_name:
        return new_brand_name
    
    return "Bilinmiyor"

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
    ("kaft.com", "Kaft"),
    ("jackjones.com", "Jack & Jones"),
    ("selected.com", "Selected"),
    ("lesbenjamins.com", "Les Benjamins"),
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
    
    # Dinamik marka tespiti
    brand = detect_brand_from_url(url)
    print(f"[DEBUG] Tespit edilen marka: {brand}")
    
    # Site-specific debugging
    if "pullandbear.com" in url:
        print(f"[DEBUG] Pull&Bear scraping başlıyor")
    elif "lesbenjamins.com" in url:
        print(f"[DEBUG] Les Benjamins scraping başlıyor")
        elif "wwfmarket.com" in url:
        print(f"[DEBUG] WWF Market scraping başlıyor")
    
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
                        print(f"[DEBUG] Mango için özel navigation başlıyor")
                        # Mango için daha agresif bot koruması aşma
                        await page.goto("https://shop.mango.com/tr", wait_until="domcontentloaded", timeout=20000)
                        await page.wait_for_timeout(5000)
                        
                        # Mango için özel stealth script
                        await page.add_init_script("""
                            // Mango için özel bot koruması aşma
                            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
                            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
                            Object.defineProperty(navigator, 'languages', { get: () => ['tr-TR', 'tr', 'en-US', 'en'] });
                            Object.defineProperty(navigator, 'permissions', { get: () => ({ query: async () => ({ state: 'granted' }) }) });
                            window.chrome = { runtime: {} };
                            
                            // Mango için özel user agent
                            Object.defineProperty(navigator, 'userAgent', {
                                get: () => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                            });
                            
                            // Mango için özel screen properties
                            Object.defineProperty(screen, 'width', { get: () => 1920 });
                            Object.defineProperty(screen, 'height', { get: () => 1080 });
                            Object.defineProperty(screen, 'availWidth', { get: () => 1920 });
                            Object.defineProperty(screen, 'availHeight', { get: () => 1040 });
                        """)
                        
                        # Mango için ek bekleme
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
                    elif "pullandbear.com" in url:
                        await page.goto("https://www.pullandbear.com/tr/", wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(3000)
                    elif "lesbenjamins.com" in url:
                        await page.goto("https://lesbenjamins.com/", wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(3000)
                    elif "wwfmarket.com" in url:
                        await page.goto("https://wwfmarket.com/tr/", wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(3000)
                except Exception as e:
                    print(f"[DEBUG] Site-specific navigation hatası: {e}")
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
                
                # Site-specific konfigürasyonu al ve veri çek
                site_config = get_site_config(url)
                if site_config:
                    print(f"[DEBUG] Site-specific konfigürasyon kullanılıyor")
                    site_title, site_price, site_old_price, site_image = await extract_with_site_config(page, url, site_config)
                else:
                    site_title, site_price, site_old_price, site_image = None, None, None, None
                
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
                    
                    # Site-specific başlık varsa kullan
                    if site_title:
                        title = site_title
                        print(f"[DEBUG] Site-specific başlık kullanıldı: {title}")
                    elif not title:
                        title = "Başlık bulunamadı"
                    
                    # Mango için özel başlık çekme
                    if "mango.com" in url and (not title or title == "Başlık bulunamadı" or "ACCESS DENIED" in title):
                        print(f"[DEBUG] Mango için özel başlık çekme başlıyor")
                        try:
                            # Mango için özel başlık selector'ları
                            mango_title_selectors = [
                                'h1[class*="product"]',
                                'h1[class*="title"]',
                                'h1[class*="name"]',
                                'h1',
                                'title',
                                '[data-testid*="product"]',
                                '[data-testid*="title"]',
                                '[class*="product-name"]',
                                '[class*="product-title"]'
                            ]
                            
                            for selector in mango_title_selectors:
                                try:
                                    if selector == 'title':
                                        title_element = await page.query_selector('title')
                                        if title_element:
                                            title_text = await title_element.text_content()
                                    else:
                                        title_element = await page.query_selector(selector)
                                        if title_element:
                                            title_text = await title_element.text_content()
                                    
                                    if title_text and title_text.strip() and "ACCESS DENIED" not in title_text:
                                        title = title_text.strip().upper()
                                        title = re.sub(r'[^\w\s\-\.]', '', title)
                                        title = re.sub(r'\s+', ' ', title).strip()
                                        print(f"[DEBUG] Mango başlık bulundu: {title}")
                                        break
                                except Exception as e:
                                    print(f"[DEBUG] Mango title selector hatası {selector}: {e}")
                                    continue
                        except Exception as e:
                            print(f"[DEBUG] Mango özel başlık çekme hatası: {e}")
                    

                    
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
                                '.product-title',
                                '.product-detail-name',
                                '[data-testid="product-title"]'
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
                        
                        elif "pullandbear.com" in url:
                            # Pull&Bear için özel başlık selector'ları
                            pullandbear_title_selectors = [
                                'h1[data-testid="product-detail-name"]',
                                'h1.product-name',
                                'h1.product-title',
                                'h1.title',
                                '.product-name',
                                '.product-title',
                                '.product-detail-name',
                                '[data-testid="product-title"]'
                            ]
                            for selector in pullandbear_title_selectors:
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
                        
                        elif "lesbenjamins.com" in url:
                            # Les Benjamins için özel başlık selector'ları
                            lesbenjamins_title_selectors = [
                                'h1.product-title',
                                'h1.product-name',
                                'h1.title',
                                '.product-title',
                                '.product-name',
                                '.product-detail-name',
                                '[data-testid="product-title"]',
                                '.product__title'
                            ]
                            for selector in lesbenjamins_title_selectors:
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
                        if "mango.com" in url:
                            # Mango için özel selector'lar
                            print(f"[DEBUG] Mango için özel görsel çekme başlıyor")
                            mango_selectors = [
                                'img[src*="shop.mango.com/assets"]',
                                'img[srcset*="shop.mango.com/assets"]',
                                'img[data-nimg="1"]',
                                'img[style*="color:transparent"]',
                                'img[decoding="async"]',
                                'img[class*="ImageGridItem"]',
                                'img[class*="image"]',
                                'img[data-testid="product-image"]',
                                'img[class*="product"]',
                                'img[src*="mango"]'
                            ]
                            for selector in mango_selectors:
                                try:
                                    img_elements = await page.query_selector_all(selector)
                                    for img in img_elements:
                                        # Önce srcset'i kontrol et
                                        srcset = await img.get_attribute('srcset')
                                        src = await img.get_attribute('src')
                                        
                                        # srcset'ten en yüksek kaliteli görseli al
                                        if srcset:
                                            srcset_parts = srcset.split(',')
                                            highest_res = None
                                            max_width = 0
                                            
                                            for part in srcset_parts:
                                                part = part.strip()
                                                if ' ' in part:
                                                    url_part, size_part = part.rsplit(' ', 1)
                                                    if 'w' in size_part:
                                                        width = int(size_part.replace('w', ''))
                                                        if width > max_width:
                                                            max_width = width
                                                            highest_res = url_part.strip()
                                            
                                            if highest_res:
                                                src = highest_res
                                        
                                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            # Relative URL'yi absolute yap
                                            if src.startswith('//'):
                                                src = 'https:' + src
                                            elif src.startswith('/'):
                                                from urllib.parse import urlparse
                                                parsed = urlparse(url)
                                                src = f"{parsed.scheme}://{parsed.netloc}{src}"
                                            
                                            # URL'deki boyut parametrelerini optimize et
                                            if 'w=' in src and 'h=' in src:
                                                src = re.sub(r'w=\d+', 'w=800', src)
                                                src = re.sub(r'h=\d+', 'h=1200', src)
                                            
                                            image = src
                                            print(f"[DEBUG] Mango görsel bulundu: {image}")
                                            break
                                    if image:
                                        break
                                except Exception as e:
                                    print(f"[DEBUG] Mango image selector hatası {selector}: {e}")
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
                                'img[alt*="product"]',
                                'img[data-testid="product-image"]',
                                'img[class*="product-detail-image"]'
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
                        
                        elif "pullandbear.com" in url:
                            # Pull&Bear için özel selector'lar
                            pullandbear_selectors = [
                                'img[data-testid="product-detail-image"]',
                                'img[class*="product-image"]',
                                'img[class*="main-image"]',
                                'img[src*="pullandbear"]',
                                'img[alt*="product"]',
                                'img[class*="product-detail-image"]',
                                'img[data-testid="product-image"]'
                            ]
                            for selector in pullandbear_selectors:
                                try:
                                    img = await page.query_selector(selector)
                                    if img:
                                        src = await img.get_attribute('src')
                                        if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
                                            image = src
                                            break
                                except:
                                    continue
                        
                        elif "lesbenjamins.com" in url:
                            # Les Benjamins için özel selector'lar
                            lesbenjamins_selectors = [
                                'img[class*="product-image"]',
                                'img[class*="main-image"]',
                                'img[src*="lesbenjamins"]',
                                'img[alt*="product"]',
                                'img[class*="product-detail-image"]',
                                'img[data-testid="product-image"]',
                                'img[class*="product__image"]'
                            ]
                            for selector in lesbenjamins_selectors:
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

                # Site-specific görsel varsa kullan
                if site_image:
                    image = site_image
                    print(f"[DEBUG] Site-specific görsel kullanıldı: {image}")

                # Site-specific fiyat varsa kullan
                if site_price:
                    price = str(site_price)
                    print(f"[DEBUG] Site-specific fiyat kullanıldı: {price}")
                
                if not site_price:
                # Fiyat çek - İndirimli fiyat öncelikli
                price = None
                try:
                    # İndirimli fiyat öncelikli selector'lar
                    discount_price_selectors = [
                        '.price-current',
                        '.sale-price',
                        '.discount-price',
                        '.price-sale',
                        '.product-sale',
                        '.current-price',
                        '.final-price',
                        '.price-final',
                        '[data-testid="current-price"]',
                        '[data-testid="sale-price"]',
                        '[class*="current"][class*="price"]',
                        '[class*="sale"][class*="price"]',
                        '[class*="discount"][class*="price"]'
                    ]
                    
                    # Genel fiyat selector'ları
                    general_price_selectors = [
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
                    
                    # Önce indirimli fiyat ara
                    for selector in discount_price_selectors:
                        try:
                            price_elements = await page.query_selector_all(selector)
                            for element in price_elements:
                                text = await element.text_content()
                                if text and ('₺' in text or 'TL' in text):
                                    # İndirimli fiyat regex'i
                                    price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                                    match = price_pattern.search(text)
                                    if match:
                                        price = match.group(1)
                                        print(f"[DEBUG] İndirimli fiyat bulundu: {price}")
                                        break
                            if price:
                                break
                        except:
                            continue
                    

                    
                    # İndirimli fiyat bulunamadıysa genel fiyat ara
                    if not price:
                        for selector in general_price_selectors:
                            try:
                                price_elements = await page.query_selector_all(selector)
                                for element in price_elements:
                                    text = await element.text_content()
                                    if text and ('₺' in text or 'TL' in text):
                                        # Fiyat regex'i
                                        price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                                        match = price_pattern.search(text)
                                        if match:
                                            price = match.group(1)
                                            print(f"[DEBUG] Genel fiyat bulundu: {price}")
                                            break
                                if price:
                                    break
                            except:
                                continue
                    

                    
                    # Regex fallback - Boyner'deki başarılı yaklaşım
                    if not price:
                        try:
                        page_text = await page.text_content()
                        price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                        match = price_pattern.search(page_text)
                        if match:
                            price = match.group(1)
                        else:
                                price = "Fiyat bulunamadı"
                        except Exception as e:
                            print(f"[DEBUG] Page text content hatası: {e}")
                            price = "Fiyat bulunamadı"
                    
                                        # Site-specific fiyat çekme (basitleştirilmiş)
                    if not price or price == "Fiyat bulunamadı":
                        print(f"[DEBUG] Site-specific fiyat çekme deneniyor...")
                        # Site-specific configuration zaten yukarıda çalışıyor, burada ekstra bir şey yapmaya gerek yok
                                except Exception as e:
                    print(f"[HATA] Fiyat çekilemedi: {e}")
                    price = "Fiyat bulunamadı"

                # Eski fiyat çekme
                old_price = None
                if site_old_price:
                    old_price = str(site_old_price)
                    print(f"[DEBUG] Site-specific eski fiyat kullanıldı: {old_price}")
                else:
                    try:
                        # Eski fiyat selector'ları
                        old_price_selectors = [
                            '.old-price',
                            '.price-old',
                            '.original-price',
                            '.price-original',
                            '.price-before',
                            '.price-previous',
                            's.price',
                            'del.price',
                            '[class*="old"][class*="price"]',
                            '[class*="original"][class*="price"]'
                        ]
                        
                        for selector in old_price_selectors:
                            try:
                                old_price_elements = await page.query_selector_all(selector)
                                for element in old_price_elements:
                                        text = await element.text_content()
                                        if text and ('₺' in text or 'TL' in text):
                                            price_pattern = re.compile(r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2}\s*(?:₺|TL)|[0-9]{1,3}(?:\.[0-9]{3})*\s*(?:₺|TL)|[0-9]+(?:\.[0-9]{2})?\s*(?:₺|TL))')
                                            match = price_pattern.search(text)
                                            if match:
                                            old_price = match.group(1)
                                            print(f"[DEBUG] Eski fiyat bulundu: {old_price}")
                                                break
                                if old_price:
                                        break
                                except:
                                    continue
                                except Exception as e:
                        print(f"[HATA] Eski fiyat çekilemedi: {e}")

                print(f"[DEBUG] Çekilen başlık: {title}")
                print(f"[DEBUG] Çekilen fiyat: {price}")
                print(f"[DEBUG] Çekilen eski fiyat: {old_price}")
                print(f"[DEBUG] Çekilen marka: {brand}")
                print(f"[DEBUG] Çekilen görsel: {image}")
                
                result = {
                    "id": str(uuid.uuid4()),
                    "url": url,
                    "name": title.strip() if title else "İsim bulunamadı",
                    "price": price,
                    "old_price": old_price,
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
            "old_price": None,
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

@app.route("/admin/brands")
@login_required
def manage_brands():
    """Dinamik markaları yönet"""
    dynamic_brands = load_dynamic_brands()
    all_brands = BRANDS + dynamic_brands
    return render_template("manage_brands.html", brands=all_brands, dynamic_brands=dynamic_brands)

@app.route("/admin/brands/add", methods=["POST"])
@login_required
def add_brand_manual():
    """Manuel olarak marka ekle"""
    domain = request.form.get("domain")
    brand_name = request.form.get("brand_name")
    
    if domain and brand_name:
        dynamic_brands = load_dynamic_brands()
        
        # Zaten var mı kontrol et
        for existing_domain, existing_name in dynamic_brands:
            if existing_domain == domain:
                flash("Bu domain zaten mevcut", "error")
                return redirect(url_for("manage_brands"))
        
        # Yeni markayı ekle
        new_brand = (domain, brand_name)
        dynamic_brands.append(new_brand)
        save_dynamic_brands(dynamic_brands)
        
        flash(f"Marka başarıyla eklendi: {domain} -> {brand_name}", "success")
    else:
        flash("Domain ve marka adı gerekli", "error")
    
    return redirect(url_for("manage_brands"))

@app.route("/admin/brands/delete/<domain>", methods=["POST"])
@login_required
def delete_brand(domain):
    """Dinamik markayı sil"""
    dynamic_brands = load_dynamic_brands()
    
    # Markayı bul ve sil
    for i, (brand_domain, brand_name) in enumerate(dynamic_brands):
        if brand_domain == domain:
            deleted_brand = dynamic_brands.pop(i)
            save_dynamic_brands(dynamic_brands)
            flash(f"Marka silindi: {deleted_brand[0]} -> {deleted_brand[1]}", "success")
            break
    else:
        flash("Marka bulunamadı", "error")
    
    return redirect(url_for("manage_brands"))

@app.route("/dashboard")
@login_required
def dashboard():
    products = current_user.get_products()
    return render_template("dashboard.html", products=products)

@app.route("/profile")
@login_required
def profile():
    """Kullanıcının profil sayfası"""
    return render_template("profile.html", user=current_user)

@app.route("/profile/settings", methods=["GET", "POST"])
@login_required
def profile_settings():
    """Hesap ayarları sayfası"""
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        current_password = request.form.get("current_password")
        new_password = request.form.get("new_password")
        
        if username and username != current_user.username:
            if User.get_by_username(username):
                flash("Bu kullanıcı adı zaten kullanılıyor", "error")
            else:
                current_user.username = username
                current_user.save()
                flash("Kullanıcı adı güncellendi", "success")
        
        if email and email != current_user.email:
            if User.get_by_email(email):
                flash("Bu e-posta adresi zaten kullanılıyor", "error")
            else:
                current_user.email = email
                current_user.save()
                flash("E-posta adresi güncellendi", "success")
        
        if current_password and new_password:
            if current_user.check_password(current_password):
                current_user.set_password(new_password)
                current_user.save()
                flash("Şifre güncellendi", "success")
            else:
                flash("Mevcut şifre yanlış", "error")
    
    return render_template("profile_settings.html", user=current_user)

@app.route("/profile/preferences", methods=["GET", "POST"])
@login_required
def profile_preferences():
    """Kullanıcı tercihleri sayfası"""
    if request.method == "POST":
        theme = request.form.get("theme", "light")
        language = request.form.get("language", "tr")
        notifications = request.form.get("notifications", "off") == "on"
        
        # Tercihleri kaydet (şimdilik session'da)
        session['user_theme'] = theme
        session['user_language'] = language
        session['user_notifications'] = notifications
        
        flash("Tercihleriniz güncellendi", "success")
    
    return render_template("profile_preferences.html", user=current_user)

@app.route("/profile/collections")
@login_required
def profile_collections():
    """Kullanıcının koleksiyonları sayfası"""
    collections = Collection.get_user_collections(current_user.id)
    return render_template("profile_collections.html", collections=collections)

@app.route("/profile/favorites")
@login_required
def profile_favorites():
    """Kullanıcının favorileri sayfası"""
    products = Product.get_user_products(current_user.id)
    return render_template("profile_favorites.html", products=products)

@app.route("/profile/<profile_url>")
def public_profile(profile_url):
    """Kullanıcının public profilini göster"""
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
        remember = request.form.get("remember") == "1"
        
        user = User.get_by_username(username)
        if user and user.check_password(password):
            login_user(user, remember=remember)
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
        confirm_password = request.form.get("confirm_password")
        
        # Form validasyonu
        if not username or not email or not password or not confirm_password:
            flash("Tüm alanları doldurun", "error")
            return render_template("register.html")
        
        if len(username) < 3:
            flash("Kullanıcı adı en az 3 karakter olmalıdır", "error")
            return render_template("register.html")
        
        if len(password) < 6:
            flash("Şifre en az 6 karakter olmalıdır", "error")
            return render_template("register.html")
        
        if password != confirm_password:
            flash("Şifreler eşleşmiyor", "error")
            return render_template("register.html")
        
        try:
            # Kullanıcı adı kontrolü
            if User.get_by_username(username):
                flash("Bu kullanıcı adı zaten kullanılıyor", "error")
                return render_template("register.html")
            
            # Email kontrolü
            if User.get_by_email(email):
                flash("Bu email adresi zaten kullanılıyor", "error")
                return render_template("register.html")
            
            # Veritabanını başlat (eğer yoksa)
            from models import init_db
            init_db()
            
            user = User.create(username, email, password)
            if user:
                login_user(user)
                flash("Hesabınız başarıyla oluşturuldu!", "success")
                return redirect(url_for("dashboard"))
            else:
                flash("Kayıt sırasında bir hata oluştu", "error")
        except Exception as e:
            print(f"[HATA] Kayıt hatası: {e}")
            flash(f"Kayıt sırasında bir hata oluştu: {str(e)}", "error")
    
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

@app.route("/price-tracking")
@login_required
def price_tracking():
    """Fiyat takip ana sayfası"""
    from models import PriceTracking
    
    # Kullanıcının fiyat takiplerini getir
    tracking_items = PriceTracking.get_user_tracking(current_user.id)
    
    # İstatistikleri hesapla
    tracking_stats = {
        'total_products': len(tracking_items),
        'active_alerts': sum(1 for item in tracking_items if item[7]),  # alert_price
        'price_drops': sum(1 for item in tracking_items if float(item[4] or 0) < 0),  # price_change
        'total_savings': abs(sum(float(item[4] or 0) for item in tracking_items if float(item[4] or 0) < 0))
    }
    
    return render_template("price_tracking.html", 
                         tracking_items=tracking_items, 
                         tracking_stats=tracking_stats)

@app.route("/price-tracking/add", methods=["POST"])
@login_required
def add_price_tracking():
    """Yeni fiyat takibi ekle"""
    from models import PriceTracking, Product
    
    product_name = request.form.get("product_name")
    current_price = request.form.get("current_price")
    alert_price = request.form.get("alert_price")
    
    if not product_name or not current_price:
        flash("Ürün adı ve fiyat gereklidir", "error")
        return redirect(url_for("price_tracking"))
    
    try:
        # Önce ürünü oluştur
        product = Product.create(
            user_id=current_user.id,
            name=product_name,
            price=current_price,
            image=None,
            brand="Bilinmeyen",
            url="#"
        )
        
        # Fiyat takibini oluştur
        PriceTracking.create(
            user_id=current_user.id,
            product_id=product.id,
            current_price=current_price,
            alert_price=alert_price if alert_price else None
        )
        
        flash("Fiyat takibi başarıyla eklendi", "success")
        
    except Exception as e:
        flash(f"Fiyat takibi eklenirken hata oluştu: {str(e)}", "error")
    
    return redirect(url_for("price_tracking"))

@app.route("/price-tracking/<tracking_id>/history")
@login_required
def get_price_history(tracking_id):
    """Fiyat geçmişini JSON olarak döndür"""
    import sqlite3
    from datetime import datetime, timedelta
    
    conn = sqlite3.connect('favit.db')
    cursor = conn.cursor()
    
    # Son 30 günün fiyat geçmişini getir
    thirty_days_ago = datetime.now() - timedelta(days=30)
    
    cursor.execute('''
        SELECT price, recorded_at 
        FROM price_history 
        WHERE product_id = ? AND recorded_at >= ?
        ORDER BY recorded_at ASC
    ''', (tracking_id, thirty_days_ago))
    
    history_data = cursor.fetchall()
    conn.close()
    
    # Veriyi Chart.js için formatla
    labels = []
    prices = []
    
    for price, recorded_at in history_data:
        # Tarihi formatla
        if isinstance(recorded_at, str):
            dt = datetime.fromisoformat(recorded_at.replace('Z', '+00:00'))
        else:
            dt = recorded_at
        
        labels.append(dt.strftime('%d.%m'))
        prices.append(float(price.replace('₺', '').replace('TL', '').replace(',', '').strip()))
    
    return jsonify({
        'labels': labels,
        'prices': prices
    })

@app.route("/price-tracking/update-alert", methods=["POST"])
@login_required
def update_price_alert():
    """Fiyat alarmını güncelle"""
    import sqlite3
    
    tracking_id = request.form.get("tracking_id")
    alert_price = request.form.get("alert_price")
    
    if not tracking_id:
        return jsonify({"success": False, "message": "Takip ID gerekli"})
    
    try:
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE price_tracking 
            SET alert_price = ? 
            WHERE id = ? AND user_id = ?
        ''', (alert_price, tracking_id, current_user.id))
        
        conn.commit()
        conn.close()
        
        return jsonify({"success": True})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route("/price-tracking/<tracking_id>/remove", methods=["DELETE"])
@login_required
def remove_price_tracking(tracking_id):
    """Fiyat takibini kaldır"""
    import sqlite3
    
    try:
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE price_tracking 
            SET is_active = 0 
            WHERE id = ? AND user_id = ?
        ''', (tracking_id, current_user.id))
        
        conn.commit()
        conn.close()
        
        return jsonify({"success": True})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route("/price-tracking/update-prices")
@login_required
def update_prices():
    """Otomatik fiyat güncellemesi simüle et"""
    from models import PriceTracking
    import random
    
    tracking_items = PriceTracking.get_user_tracking(current_user.id)
    updated_count = 0
    notifications = []
    
    for item in tracking_items:
        tracking_id = item[0]
        current_price = float(item[3] or 0)
        original_price = float(item[5] or 0)
        alert_price = float(item[7] or 0) if item[7] else None
        
        # Simüle edilmiş fiyat değişimi (-%10 ile +%5 arası)
        price_change = random.uniform(-0.1, 0.05)
        new_price = current_price * (1 + price_change)
        
        # Fiyatı güncelle
        PriceTracking.update_price(tracking_id, new_price)
        updated_count += 1
        
        # Bildirim kontrolü
        if new_price < current_price:
            # Fiyat düştü
            notifications.append({
                'type': 'price_drop',
                'message': f"📉 {item[10]} ürününün fiyatı {current_price:.2f}₺'den {new_price:.2f}₺'ye düştü!",
                'product_name': item[10],
                'old_price': current_price,
                'new_price': new_price
            })
        
        elif new_price > current_price:
            # Fiyat yükseldi
            notifications.append({
                'type': 'price_increase',
                'message': f"📈 {item[10]} ürününün fiyatı {current_price:.2f}₺'den {new_price:.2f}₺'ye yükseldi.",
                'product_name': item[10],
                'old_price': current_price,
                'new_price': new_price
            })
        
        # Alarm kontrolü
        if alert_price and new_price <= alert_price:
            notifications.append({
                'type': 'price_alert',
                'message': f"🚨 {item[10]} ürünü alarm fiyatına ({alert_price:.2f}₺) ulaştı! Şu anki fiyat: {new_price:.2f}₺",
                'product_name': item[10],
                'alert_price': alert_price,
                'current_price': new_price
            })
    
    return jsonify({
        "success": True, 
        "updated": updated_count > 0,
        "notifications": notifications
    })

# Bildirim sistemi için yeni rotalar
@app.route("/notifications")
@login_required
def get_notifications():
    """Kullanıcının bildirimlerini getir"""
    from models import PriceTracking
    import random
    
    # Simüle edilmiş bildirimler (gerçek uygulamada veritabanından gelecek)
    notifications = []
    
    # Son fiyat güncellemelerinden bildirimler oluştur
    tracking_items = PriceTracking.get_user_tracking(current_user.id)
    
    for item in tracking_items:
        current_price = float(item[3] or 0)
        original_price = float(item[5] or 0)
        alert_price = float(item[7] or 0) if item[7] else None
        
        # Fiyat değişimi hesapla
        price_change = current_price - original_price
        change_percent = (price_change / original_price) * 100 if original_price > 0 else 0
        
        if price_change < 0:
            # Fiyat düştü
            notifications.append({
                'id': f"notif_{len(notifications)}",
                'type': 'price_drop',
                'title': 'Fiyat Düştü! 📉',
                'message': f"{item[10]} ürününün fiyatı %{abs(change_percent):.1f} düştü",
                'details': f"Eski fiyat: {original_price:.2f}₺ → Yeni fiyat: {current_price:.2f}₺",
                'product_name': item[10],
                'timestamp': item[9] if item[9] else 'Şimdi',
                'is_read': False
            })
        elif price_change > 0:
            # Fiyat yükseldi
            notifications.append({
                'id': f"notif_{len(notifications)}",
                'type': 'price_increase',
                'title': 'Fiyat Yükseldi 📈',
                'message': f"{item[10]} ürününün fiyatı %{change_percent:.1f} yükseldi",
                'details': f"Eski fiyat: {original_price:.2f}₺ → Yeni fiyat: {current_price:.2f}₺",
                'product_name': item[10],
                'timestamp': item[9] if item[9] else 'Şimdi',
                'is_read': False
            })
        
        # Alarm kontrolü
        if alert_price and current_price <= alert_price:
            notifications.append({
                'id': f"notif_{len(notifications)}",
                'type': 'price_alert',
                'title': 'Fiyat Alarmı! 🚨',
                'message': f"{item[10]} ürünü alarm fiyatına ulaştı",
                'details': f"Alarm fiyatı: {alert_price:.2f}₺, Şu anki fiyat: {current_price:.2f}₺",
                'product_name': item[10],
                'timestamp': item[9] if item[9] else 'Şimdi',
                'is_read': False
            })
    
    return jsonify({
        "success": True,
        "notifications": notifications,
        "unread_count": len([n for n in notifications if not n['is_read']])
    })

@app.route("/notifications/mark-read/<notification_id>", methods=["POST"])
@login_required
def mark_notification_read(notification_id):
    """Bildirimi okundu olarak işaretle"""
    # Gerçek uygulamada veritabanında güncellenecek
    return jsonify({"success": True})

@app.route("/notifications/mark-all-read", methods=["POST"])
@login_required
def mark_all_notifications_read():
    """Tüm bildirimleri okundu olarak işaretle"""
    # Gerçek uygulamada veritabanında güncellenecek
    return jsonify({"success": True})

# Yeni rotalar: Ürünleri fiyat takibine ekleme/kaldırma
@app.route("/product/<product_id>/add-to-tracking", methods=["POST"])
@login_required
def add_product_to_tracking(product_id):
    """Ürünü fiyat takibine ekle"""
    from models import PriceTracking, Product
    
    try:
        # Ürünü kontrol et
        product = Product.get_by_id(product_id)
        if not product:
            return jsonify({"success": False, "message": "Ürün bulunamadı"})
        
        # Kullanıcının bu ürünü zaten takip edip etmediğini kontrol et
        existing_tracking = PriceTracking.get_by_product_and_user(product_id, current_user.id)
        if existing_tracking:
            return jsonify({"success": False, "message": "Bu ürün zaten takip ediliyor"})
        
        # Fiyatı sayısal değere çevir
        try:
            price_str = product.price.replace('₺', '').replace(',', '').strip()
            current_price = float(price_str)
        except:
            current_price = 0.0
        
        # Fiyat takibine ekle
        tracking_id = PriceTracking.create(
            product_id=product_id,
            user_id=current_user.id,
            current_price=current_price,
            original_price=current_price,
            alert_price=current_price * 0.9  # %10 indirim alarmı
        )
        
        if tracking_id:
            return jsonify({
                "success": True, 
                "message": f"{product.name} fiyat takibine eklendi",
                "tracking_id": tracking_id
            })
        else:
            return jsonify({"success": False, "message": "Fiyat takibi eklenirken hata oluştu"})
            
    except Exception as e:
        print(f"[HATA] Fiyat takibi ekleme hatası: {e}")
        return jsonify({"success": False, "message": "Bir hata oluştu"})

@app.route("/product/<product_id>/remove-from-tracking", methods=["POST"])
@login_required
def remove_product_from_tracking(product_id):
    """Ürünü fiyat takibinden kaldır"""
    from models import PriceTracking, Product
    
    try:
        # Ürünü kontrol et
        product = Product.get_by_id(product_id)
        if not product:
            return jsonify({"success": False, "message": "Ürün bulunamadı"})
        
        # Takip kaydını bul ve kaldır
        tracking = PriceTracking.get_by_product_and_user(product_id, current_user.id)
        if not tracking:
            return jsonify({"success": False, "message": "Bu ürün takip edilmiyor"})
        
        success = PriceTracking.remove_tracking(tracking[0])  # tracking[0] = tracking_id
        
        if success:
            return jsonify({
                "success": True, 
                "message": f"{product.name} fiyat takibinden kaldırıldı"
            })
        else:
            return jsonify({"success": False, "message": "Fiyat takibi kaldırılırken hata oluştu"})
            
    except Exception as e:
        print(f"[HATA] Fiyat takibi kaldırma hatası: {e}")
        return jsonify({"success": False, "message": "Bir hata oluştu"})

@app.route("/product/<product_id>/tracking-status")
@login_required
def get_product_tracking_status(product_id):
    """Ürünün fiyat takip durumunu kontrol et"""
    from models import PriceTracking
    
    try:
        tracking = PriceTracking.get_by_product_and_user(product_id, current_user.id)
        is_tracked = tracking is not None
        
        return jsonify({
            "success": True,
            "is_tracked": is_tracked,
            "tracking_id": tracking[0] if tracking else None
        })
        
    except Exception as e:
        print(f"[HATA] Takip durumu kontrol hatası: {e}")
        return jsonify({"success": False, "is_tracked": False})



@app.errorhandler(405)
def method_not_allowed(e):
    return redirect(url_for("index"))

if __name__ == "__main__":
    # Veritabanını başlat
    from models import init_db
    init_db()
    print("[INFO] Veritabanı başlatıldı")
    
    app.run(host="0.0.0.0", port=5053)