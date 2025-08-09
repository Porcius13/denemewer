#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Sahibinden.com Scraper Test
"""

import sys
import json
from sahibinden_scraper import SahibindenScraper

def test_sahibinden_scraper():
    """Sahibinden.com scraper'ını test et"""
    
    # Test URL'leri
    test_urls = [
        "https://www.sahibinden.com/ilan/vasita-arazi-suv-pickup-lada-turkiye-de-tek-lada-niva-dolu-dolu-asiri-emek-verilmis-restore-1249924513/detay",
        # Diğer test URL'leri buraya eklenebilir
    ]
    
    scraper = SahibindenScraper()
    
    for i, url in enumerate(test_urls, 1):
        print(f"\n{'='*60}")
        print(f"TEST {i}: {url}")
        print(f"{'='*60}")
        
        try:
            result = scraper.scrape_product(url)
            
            if result:
                print("✅ BAŞARILI!")
                print(f"📝 Başlık: {result['title']}")
                print(f"💰 Fiyat: {result['price']} TL")
                print(f"💰 Fiyat Metni: {result['price_text']}")
                print(f"🏷️  Marka: {result['brand']}")
                print(f"🖼️  Ana Görsel: {result['image']}")
                print(f"🖼️  Toplam Görsel: {len(result['images'])}")
                
                if result['details']:
                    print(f"📋 Detaylar:")
                    for key, value in result['details'].items():
                        print(f"   • {key}: {value}")
                
                if result['description']:
                    print(f"📄 Açıklama: {result['description'][:200]}...")
                
                # JSON olarak kaydet
                with open(f"sahibinden_test_{i}.json", "w", encoding="utf-8") as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                print(f"💾 Sonuç 'sahibinden_test_{i}.json' dosyasına kaydedildi.")
                
            else:
                print("❌ BAŞARISIZ!")
                print("Veri çekilemedi.")
                
        except Exception as e:
            print(f"❌ HATA: {e}")
        
        print(f"\n{'-'*60}")

def test_specific_url():
    """Belirli bir URL'i test et"""
    
    url = input("Test edilecek Sahibinden.com URL'ini girin: ").strip()
    
    if not url:
        print("URL girilmedi!")
        return
    
    if "sahibinden.com" not in url:
        print("Bu URL Sahibinden.com'a ait değil!")
        return
    
    scraper = SahibindenScraper()
    
    print(f"\n{'='*60}")
    print(f"TEST: {url}")
    print(f"{'='*60}")
    
    try:
        result = scraper.scrape_product(url)
        
        if result:
            print("✅ BAŞARILI!")
            print(f"📝 Başlık: {result['title']}")
            print(f"💰 Fiyat: {result['price']} TL")
            print(f"💰 Fiyat Metni: {result['price_text']}")
            print(f"🏷️  Marka: {result['brand']}")
            print(f"🖼️  Ana Görsel: {result['image']}")
            print(f"🖼️  Toplam Görsel: {len(result['images'])}")
            
            if result['details']:
                print(f"📋 Detaylar:")
                for key, value in result['details'].items():
                    print(f"   • {key}: {value}")
            
            if result['description']:
                print(f"📄 Açıklama: {result['description'][:200]}...")
            
            # JSON olarak kaydet
            with open("sahibinden_custom_test.json", "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(f"💾 Sonuç 'sahibinden_custom_test.json' dosyasına kaydedildi.")
            
        else:
            print("❌ BAŞARISIZ!")
            print("Veri çekilemedi.")
            
    except Exception as e:
        print(f"❌ HATA: {e}")

if __name__ == "__main__":
    print("🚗 Sahibinden.com Scraper Test")
    print("1. Hazır test URL'leri ile test et")
    print("2. Kendi URL'in ile test et")
    
    choice = input("\nSeçiminizi yapın (1/2): ").strip()
    
    if choice == "1":
        test_sahibinden_scraper()
    elif choice == "2":
        test_specific_url()
    else:
        print("Geçersiz seçim!")
