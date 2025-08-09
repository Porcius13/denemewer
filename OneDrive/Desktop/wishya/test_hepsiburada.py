#!/usr/bin/env python3
"""
Hepsiburada Scraper Test
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from hepsiburada_scraper import scrape_hepsiburada_product
from scraper import scrape_product

def test_hepsiburada():
    """Hepsiburada scraper test"""
    print("=== Hepsiburada Scraper Test ===")
    
    # Test URL'i
    test_url = "https://www.hepsiburada.com/gipta-pera-ciltli-deri-kapak-9x14-cizgisiz-defter-pm-HBC00002QG0EE"
    
    print(f"Test URL: {test_url}")
    print("\n1. Özel Hepsiburada Scraper Test:")
    print("-" * 50)
    
    # Özel Hepsiburada scraper test
    result1 = scrape_hepsiburada_product(test_url)
    if result1:
        print("✅ Başarılı!")
        print(f"Başlık: {result1.get('title', 'N/A')}")
        print(f"Mevcut Fiyat: {result1.get('current_price', 'N/A')}")
        print(f"İndirimsiz Fiyat: {result1.get('original_price', 'N/A')}")
        print(f"Marka: {result1.get('brand', 'N/A')}")
        print(f"Görsel: {result1.get('image', 'N/A')}")
    else:
        print("❌ Başarısız!")
    
    print("\n2. Genel Scraper Test:")
    print("-" * 50)
    
    # Genel scraper test
    result2 = scrape_product(test_url)
    if result2:
        print("✅ Başarılı!")
        print(f"Başlık: {result2.get('title', 'N/A')}")
        print(f"Fiyat: {result2.get('price', 'N/A')}")
        print(f"İndirimsiz Fiyat: {result2.get('original_price', 'N/A')}")
        print(f"Marka: {result2.get('brand', 'N/A')}")
        print(f"Görsel: {result2.get('image', 'N/A')}")
    else:
        print("❌ Başarısız!")
    
    print("\n=== Test Tamamlandı ===")

if __name__ == "__main__":
    test_hepsiburada()
