#!/usr/bin/env python3
"""
Evrensel Scraper Test Dosyası
Farklı sitelerden veri çekme testleri
"""

import asyncio
import time
from universal_scraper import UniversalScraper

def test_single_sites():
    """Tek tek site testleri"""
    scraper = UniversalScraper()
    
    # Test URL'leri
    test_cases = [
        {
            "name": "Hepsiburada",
            "url": "https://www.hepsiburada.com/gipta-pera-ciltli-deri-kapak-9x14-cizgisiz-defter-pm-HBC00002QG0EE",
            "expected_site": "Hepsiburada"
        },
        {
            "name": "Sahibinden",
            "url": "https://www.sahibinden.com/ilan/vasita-arazi-suv-pickup-lada-turkiye-de-tek-lada-niva-dolu-dolu-asiri-emek-verilmis-restore-1249924513/detay",
            "expected_site": "Sahibinden"
        },
        {
            "name": "Zara",
            "url": "https://www.zara.com/tr/tr/oversize-blazer-p04234543.html",
            "expected_site": "Zara"
        },
        {
            "name": "Mango",
            "url": "https://shop.mango.com/tr/kadin/elbiseler-midi/elbise-midi_47096023.html",
            "expected_site": "Mango"
        },
        {
            "name": "H&M",
            "url": "https://www2.hm.com/tr_tr/productpage.1234567890.html",
            "expected_site": "H&M"
        }
    ]
    
    print("=== Tek Site Testleri ===")
    
    for test_case in test_cases:
        print(f"\n--- {test_case['name']} Testi ---")
        print(f"URL: {test_case['url']}")
        
        start_time = time.time()
        result = scraper.scrape_product_sync(test_case['url'])
        end_time = time.time()
        
        if result:
            print(f"✅ BAŞARILI - {end_time - start_time:.2f}s")
            print(f"   Site: {result['site']} (Beklenen: {test_case['expected_site']})")
            print(f"   Başlık: {result['title'][:50]}...")
            print(f"   Fiyat: {result['price']}")
            print(f"   Marka: {result['brand']}")
            print(f"   Görsel: {result['image'][:50]}...")
            
            if 'original_price' in result:
                print(f"   İndirimsiz: {result['original_price']}")
        else:
            print(f"❌ BAŞARISIZ - {end_time - start_time:.2f}s")
        
        time.sleep(2)  # Rate limiting

def test_unknown_sites():
    """Bilinmeyen siteler testi"""
    scraper = UniversalScraper()
    
    # Bilinmeyen site URL'leri
    unknown_sites = [
        "https://www.example-shop.com/product/123",
        "https://shop.unknown-brand.com/item/456",
        "https://www.test-store.net/product/789"
    ]
    
    print("\n=== Bilinmeyen Site Testleri ===")
    
    for url in unknown_sites:
        print(f"\n--- Bilinmeyen Site: {url} ---")
        
        start_time = time.time()
        result = scraper.scrape_product_sync(url)
        end_time = time.time()
        
        if result:
            print(f"✅ BAŞARILI - {end_time - start_time:.2f}s")
            print(f"   Site: {result['site']}")
            print(f"   Başlık: {result['title'][:50]}...")
            print(f"   Fiyat: {result['price']}")
            print(f"   Marka: {result['brand']}")
        else:
            print(f"❌ BAŞARISIZ - {end_time - start_time:.2f}s")
        
        time.sleep(2)

def test_batch_scraping():
    """Toplu scraping testi"""
    scraper = UniversalScraper()
    
    # Test URL listesi
    urls = [
        "https://www.hepsiburada.com/gipta-pera-ciltli-deri-kapak-9x14-cizgisiz-defter-pm-HBC00002QG0EE",
        "https://www.sahibinden.com/ilan/vasita-arazi-suv-pickup-lada-turkiye-de-tek-lada-niva-dolu-dolu-asiri-emek-verilmis-restore-1249924513/detay",
        "https://www.zara.com/tr/tr/oversize-blazer-p04234543.html"
    ]
    
    print("\n=== Toplu Scraping Testi ===")
    
    start_time = time.time()
    results = asyncio.run(scraper.scrape_multiple_products(urls))
    end_time = time.time()
    
    print(f"Toplam süre: {end_time - start_time:.2f}s")
    print(f"Başarılı: {len(results)}/{len(urls)}")
    
    for i, result in enumerate(results):
        if result:
            print(f"  {i+1}. {result['site']} - {result['title'][:30]}...")

def test_error_handling():
    """Hata yönetimi testi"""
    scraper = UniversalScraper()
    
    # Geçersiz URL'ler
    invalid_urls = [
        "https://www.invalid-site-12345.com/product/123",
        "https://www.hepsiburada.com/nonexistent-product",
        "https://www.sahibinden.com/invalid-page",
        "not-a-url",
        ""
    ]
    
    print("\n=== Hata Yönetimi Testi ===")
    
    for url in invalid_urls:
        print(f"\n--- Geçersiz URL: {url} ---")
        
        start_time = time.time()
        result = scraper.scrape_product_sync(url, max_retries=2)
        end_time = time.time()
        
        if result:
            print(f"⚠️  Beklenmedik başarı - {end_time - start_time:.2f}s")
        else:
            print(f"✅ Doğru hata yönetimi - {end_time - start_time:.2f}s")
        
        time.sleep(1)

def test_config_management():
    """Konfigürasyon yönetimi testi"""
    scraper = UniversalScraper()
    
    print("\n=== Konfigürasyon Yönetimi Testi ===")
    
    # Yeni site konfigürasyonu ekle
    new_config = {
        "name": "Test Site",
        "selectors": {
            "title": ["h1", ".product-title"],
            "price": [".price", "span[class*='price']"],
            "image": ["img[class*='product']", "img"]
        },
        "price_cleaner": scraper._clean_general_price,
        "image_enhancer": scraper._enhance_general_image,
        "brand_detector": scraper._detect_general_brands,
        "wait_time": 2000,
        "timeout": 30000
    }
    
    scraper.add_site_config("test-site.com", new_config)
    
    # Konfigürasyonları kaydet
    scraper.save_configs("test_configs.json")
    print("✅ Konfigürasyonlar kaydedildi")
    
    # Yeni scraper oluştur ve konfigürasyonları yükle
    new_scraper = UniversalScraper()
    new_scraper.load_configs("test_configs.json")
    print("✅ Konfigürasyonlar yüklendi")
    
    # Test et
    config = new_scraper._get_site_config("https://test-site.com/product/123")
    if config["name"] == "Test Site":
        print("✅ Yeni konfigürasyon doğru yüklendi")
    else:
        print("❌ Konfigürasyon yükleme hatası")

def test_performance():
    """Performans testi"""
    scraper = UniversalScraper()
    
    # Aynı URL'yi birden fazla kez test et
    test_url = "https://www.hepsiburada.com/gipta-pera-ciltli-deri-kapak-9x14-cizgisiz-defter-pm-HBC00002QG0EE"
    
    print("\n=== Performans Testi ===")
    
    times = []
    for i in range(3):
        print(f"Test {i+1}/3...")
        start_time = time.time()
        result = scraper.scrape_product_sync(test_url)
        end_time = time.time()
        
        if result:
            times.append(end_time - start_time)
            print(f"  Süre: {times[-1]:.2f}s")
        else:
            print("  Başarısız!")
        
        time.sleep(2)
    
    if times:
        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)
        
        print(f"\nPerformans Özeti:")
        print(f"  Ortalama: {avg_time:.2f}s")
        print(f"  Minimum: {min_time:.2f}s")
        print(f"  Maksimum: {max_time:.2f}s")

def main():
    """Ana test fonksiyonu"""
    print("🚀 Evrensel Scraper Test Başlıyor...")
    print("=" * 50)
    
    try:
        # Testleri çalıştır
        test_single_sites()
        test_unknown_sites()
        test_batch_scraping()
        test_error_handling()
        test_config_management()
        test_performance()
        
        print("\n" + "=" * 50)
        print("✅ Tüm testler tamamlandı!")
        
    except Exception as e:
        print(f"\n❌ Test hatası: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
