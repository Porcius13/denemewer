#!/usr/bin/env python3
"""
Basit Görsel Test
"""

import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

def simple_image_test():
    """Basit görsel test"""
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = None
    try:
        print("Chrome başlatılıyor...")
        driver = webdriver.Chrome(options=chrome_options)
        
        url = "https://www.hepsiburada.com/gipta-pera-ciltli-deri-kapak-9x14-cizgisiz-defter-pm-HBC00002QG0EE"
        print(f"Sayfa yükleniyor: {url}")
        
        driver.get(url)
        print("Sayfa yüklendi, 5 saniye bekleniyor...")
        time.sleep(5)
        
        print("Görsel aranıyor...")
        
        # En basit yöntem: Tüm img elementlerini bul
        img_elements = driver.find_elements(By.TAG_NAME, "img")
        print(f"Toplam {len(img_elements)} img elementi bulundu")
        
        # Hepsiburada görsellerini ara
        hepsiburada_images = []
        for i, img in enumerate(img_elements):
            try:
                src = img.get_attribute("src")
                if src and "productimages.hepsiburada.net" in src:
                    hepsiburada_images.append({
                        'index': i,
                        'src': src
                    })
                    print(f"✅ Hepsiburada görseli bulundu: {src}")
            except:
                continue
        
        print(f"\nToplam {len(hepsiburada_images)} Hepsiburada görseli bulundu")
        
        if hepsiburada_images:
            # İlk görseli al
            first_image = hepsiburada_images[0]['src']
            print(f"İlk görsel: {first_image}")
            return first_image
        else:
            print("❌ Hiçbir Hepsiburada görseli bulunamadı!")
            return None
            
    except Exception as e:
        print(f"Hata: {e}")
        return None
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    result = simple_image_test()
    print(f"\nSonuç: {result}")
