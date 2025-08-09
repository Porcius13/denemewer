#!/usr/bin/env python3
"""
Sadece Görsel Çekme Testi
"""

import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

def test_image_extraction():
    """Sadece görsel çekme testi"""
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = None
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        url = "https://www.hepsiburada.com/gipta-pera-ciltli-deri-kapak-9x14-cizgisiz-defter-pm-HBC00002QG0EE"
        print(f"Sayfa yükleniyor: {url}")
        
        driver.get(url)
        time.sleep(5)
        
        print("\n=== GÖRSEL ÇEKME TESTİ ===")
        
        # Verdiğiniz HTML koduna göre spesifik selector'lar
        image_selectors = [
            "img.i9jTSpEeoI29_M1mOKct.hb-HbImage-view__image",
            "img[class*='i9jTSpEeoI29_M1mOKct']",
            "img[class*='hb-HbImage-view__image']",
            "img[alt*='Pera Ciltli Deri Kapak']",
            "img[src*='productimages.hepsiburada.net']",
            "img[class*='product-image']",
            "img[class*='image']"
        ]
        
        image_found = False
        
        for i, selector in enumerate(image_selectors):
            print(f"\n{i+1}. Selector: {selector}")
            try:
                img_elements = driver.find_elements(By.CSS_SELECTOR, selector)
                print(f"   Bulunan element sayısı: {len(img_elements)}")
                
                for j, img in enumerate(img_elements):
                    src = img.get_attribute("src")
                    alt = img.get_attribute("alt")
                    class_attr = img.get_attribute("class")
                    
                    print(f"   Element {j+1}:")
                    print(f"     src: {src}")
                    print(f"     alt: {alt}")
                    print(f"     class: {class_attr}")
                    
                    if src and "productimages.hepsiburada.net" in src:
                        base_url = src.split('?')[0] if '?' in src else src
                        print(f"   ✅ Görsel bulundu: {base_url}")
                        image_found = True
                        break
                        
                if image_found:
                    break
                    
            except Exception as e:
                print(f"   ❌ Hata: {e}")
        
        if not image_found:
            print("\n=== GENEL IMG TARAMA ===")
            img_elements = driver.find_elements(By.TAG_NAME, "img")
            print(f"Toplam img elementi sayısı: {len(img_elements)}")
            
            for i, img in enumerate(img_elements[:10]):  # İlk 10 elementi göster
                src = img.get_attribute("src")
                alt = img.get_attribute("alt")
                class_attr = img.get_attribute("class")
                
                print(f"\nElement {i+1}:")
                print(f"  src: {src}")
                print(f"  alt: {alt}")
                print(f"  class: {class_attr}")
                
                if src and "productimages.hepsiburada.net" in src:
                    base_url = src.split('?')[0] if '?' in src else src
                    print(f"  ✅ Hepsiburada görseli bulundu: {base_url}")
                    image_found = True
                    break
        
        if not image_found:
            print("\n❌ Hiçbir görsel bulunamadı!")
        
    except Exception as e:
        print(f"Genel hata: {e}")
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    test_image_extraction()
