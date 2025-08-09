#!/usr/bin/env python3
"""
Gelişmiş Scraper Test Dosyası
Yeni özelliklerle birlikte scraping testleri
"""

import asyncio
import time
import json
from datetime import datetime
from app import scrape_product, get_scraping_stats, monitor_scraping_health, analyze_and_suggest_fixes

def test_improved_scraping():
    """Gelişmiş scraping testleri"""
    
    # Test URL'leri - Farklı zorluk seviyelerinde
    test_cases = [
        {
            "name": "Hepsiburada (Kolay)",
            "url": "https://www.hepsiburada.com/gipta-pera-ciltli-deri-kapak-9x14-cizgisiz-defter-pm-HBC00002QG0EE",
            "expected_site": "Hepsiburada",
            "difficulty": "easy"
        },
        {
            "name": "Mango (Zor - Bot Koruması)",
            "url": "https://shop.mango.com/tr/kadin/elbiseler-midi/elbise-midi_47096023.html",
            "expected_site": "Mango",
            "difficulty": "hard"
        },
        {
            "name": "Sahibinden.com (Orta)",
            "url": "https://www.sahibinden.com/ilan/vasita-arazi-suv-pickup-lada-turkiye-de-tek-lada-niva-dolu-dolu-asiri-emek-verilmis-restore-1249924513/detay",
            "expected_site": "Sahibinden.com",
            "difficulty": "medium"
        },
        {
            "name": "Zara (Orta)",
            "url": "https://www.zara.com/tr/tr/oversize-blazer-p04234543.html",
            "expected_site": "Zara",
            "difficulty": "medium"
        },
        {
            "name": "Bershka (Orta)",
            "url": "https://www.bershka.com/tr/kadin/giyim/elbiseler-c1010193204.html",
            "expected_site": "Bershka",
            "difficulty": "medium"
        }
    ]
    
    print("🚀 Gelişmiş Scraper Test Başlıyor...")
    print("=" * 60)
    
    results = []
    start_time = time.time()
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📋 Test {i}/{len(test_cases)}: {test_case['name']}")
        print(f"🔗 URL: {test_case['url']}")
        print(f"📊 Zorluk: {test_case['difficulty']}")
        print("-" * 50)
        
        test_start = time.time()
        
        try:
            # Async scraping çağrısı
            result = asyncio.run(scrape_product(test_case['url']))
            test_end = time.time()
            
            if result:
                success = (
                    result.get('name') and 
                    result.get('name') != "İsim bulunamadı" and 
                    result.get('name') != "Scraping hatası - Lütfen URL'yi kontrol edin" and
                    result.get('name') != "Scraping başarısız - Lütfen URL'yi kontrol edin"
                )
                
                if success:
                    print(f"✅ BAŞARILI - {test_end - test_start:.2f}s")
                    print(f"   📝 Başlık: {result.get('name', 'N/A')[:50]}...")
                    print(f"   💰 Fiyat: {result.get('price', 'N/A')}")
                    print(f"   🏷️  Marka: {result.get('brand', 'N/A')}")
                    print(f"   🖼️  Görsel: {'Var' if result.get('image') else 'Yok'}")
                    
                    if result.get('old_price'):
                        print(f"   💸 Eski Fiyat: {result.get('old_price')}")
                else:
                    print(f"❌ BAŞARISIZ - {test_end - test_start:.2f}s")
                    print(f"   🔍 Sonuç: {result.get('name', 'N/A')}")
                
                # Test sonucunu kaydet
                test_result = {
                    'test_name': test_case['name'],
                    'url': test_case['url'],
                    'difficulty': test_case['difficulty'],
                    'success': success,
                    'duration': test_end - test_start,
                    'result': result,
                    'timestamp': datetime.now().isoformat()
                }
                results.append(test_result)
                
            else:
                print(f"❌ BAŞARISIZ - Sonuç alınamadı")
                test_result = {
                    'test_name': test_case['name'],
                    'url': test_case['url'],
                    'difficulty': test_case['difficulty'],
                    'success': False,
                    'duration': test_end - test_start,
                    'result': None,
                    'timestamp': datetime.now().isoformat()
                }
                results.append(test_result)
                
        except Exception as e:
            print(f"❌ HATA: {e}")
            test_result = {
                'test_name': test_case['name'],
                'url': test_case['url'],
                'difficulty': test_case['difficulty'],
                'success': False,
                'duration': time.time() - test_start,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            results.append(test_result)
        
        # Testler arası bekleme
        if i < len(test_cases):
            print("⏳ Sonraki test için bekleniyor...")
            time.sleep(3)
    
    # Test sonuçlarını analiz et
    total_time = time.time() - start_time
    successful_tests = sum(1 for r in results if r.get('success', False))
    failed_tests = len(results) - successful_tests
    
    print("\n" + "=" * 60)
    print("📊 TEST SONUÇLARI")
    print("=" * 60)
    print(f"🎯 Toplam Test: {len(results)}")
    print(f"✅ Başarılı: {successful_tests}")
    print(f"❌ Başarısız: {failed_tests}")
    print(f"📈 Başarı Oranı: {(successful_tests/len(results)*100):.1f}%")
    print(f"⏱️  Toplam Süre: {total_time:.2f}s")
    print(f"⚡ Ortalama Süre: {total_time/len(results):.2f}s/test")
    
    # Zorluk seviyesine göre analiz
    difficulty_stats = {}
    for result in results:
        difficulty = result['difficulty']
        if difficulty not in difficulty_stats:
            difficulty_stats[difficulty] = {'total': 0, 'success': 0}
        difficulty_stats[difficulty]['total'] += 1
        if result.get('success', False):
            difficulty_stats[difficulty]['success'] += 1
    
    print(f"\n📊 Zorluk Seviyesi Analizi:")
    for difficulty, stats in difficulty_stats.items():
        success_rate = (stats['success'] / stats['total']) * 100
        print(f"   {difficulty.title()}: {stats['success']}/{stats['total']} ({success_rate:.1f}%)")
    
    # Scraping istatistiklerini kontrol et
    print(f"\n📈 Scraping İstatistikleri:")
    stats = get_scraping_stats()
    print(f"   Toplam İstek: {stats['total_requests']}")
    print(f"   Başarılı: {stats['successful_requests']}")
    print(f"   Başarısız: {stats['failed_requests']}")
    print(f"   Başarı Oranı: {stats['success_rate']:.1f}%")
    
    # Domain istatistikleri
    if stats['domain_stats']:
        print(f"\n🌐 Domain İstatistikleri:")
        for domain, domain_stats in stats['domain_stats'].items():
            total = domain_stats['success'] + domain_stats['failed']
            if total > 0:
                success_rate = (domain_stats['success'] / total) * 100
                print(f"   {domain}: {domain_stats['success']}/{total} ({success_rate:.1f}%)")
    
    # Hata analizi ve öneriler
    print(f"\n🔍 Hata Analizi:")
    analysis = analyze_and_suggest_fixes()
    if analysis['error_analysis']:
        print(f"   Tespit edilen hata türleri:")
        for error_type, count in analysis['error_analysis'].items():
            print(f"     {error_type}: {count} kez")
        
        if analysis['suggestions']:
            print(f"   💡 Öneriler:")
            for suggestion in analysis['suggestions']:
                print(f"     • {suggestion}")
    else:
        print(f"   🎉 Hata tespit edilmedi!")
    
    # Sonuçları dosyaya kaydet
    test_report = {
        'test_date': datetime.now().isoformat(),
        'summary': {
            'total_tests': len(results),
            'successful_tests': successful_tests,
            'failed_tests': failed_tests,
            'success_rate': (successful_tests/len(results)*100),
            'total_duration': total_time,
            'average_duration': total_time/len(results)
        },
        'difficulty_stats': difficulty_stats,
        'scraping_stats': stats,
        'error_analysis': analysis,
        'detailed_results': results
    }
    
    with open('test_report.json', 'w', encoding='utf-8') as f:
        json.dump(test_report, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 Test raporu 'test_report.json' dosyasına kaydedildi.")
    
    return test_report

def test_error_handling():
    """Hata yakalama testleri"""
    print("\n🔧 Hata Yakalama Testleri")
    print("=" * 40)
    
    # Geçersiz URL'ler
    invalid_urls = [
        "https://www.invalid-site-12345.com/product/123",
        "https://www.hepsiburada.com/nonexistent-product",
        "https://www.sahibinden.com/invalid-page",
        "not-a-url",
        ""
    ]
    
    for url in invalid_urls:
        print(f"\n🔍 Test: {url}")
        try:
            result = asyncio.run(scrape_product(url))
            if result and result.get('name') and "hata" in result.get('name', '').lower():
                print(f"✅ Doğru hata yönetimi")
            else:
                print(f"⚠️  Beklenmedik sonuç")
        except Exception as e:
            print(f"✅ Hata yakalandı: {e}")

def test_rate_limiting():
    """Rate limiting testi"""
    print("\n⏱️ Rate Limiting Testi")
    print("=" * 30)
    
    # Aynı domain'e hızlı istekler
    test_url = "https://www.hepsiburada.com/gipta-pera-ciltli-deri-kapak-9x14-cizgisiz-defter-pm-HBC00002QG0EE"
    
    print(f"🔗 Test URL: {test_url}")
    print(f"⚡ Hızlı istekler gönderiliyor...")
    
    start_time = time.time()
    
    for i in range(3):
        print(f"   İstek {i+1}/3...")
        try:
            result = asyncio.run(scrape_product(test_url))
            if result:
                print(f"   ✅ Başarılı")
            else:
                print(f"   ❌ Başarısız")
        except Exception as e:
            print(f"   ❌ Hata: {e}")
    
    total_time = time.time() - start_time
    print(f"⏱️ Toplam süre: {total_time:.2f}s")
    print(f"📊 Ortalama: {total_time/3:.2f}s/istek")

def main():
    """Ana test fonksiyonu"""
    print("🚀 Gelişmiş Scraper Test Suite")
    print("=" * 50)
    
    try:
        # Ana testleri çalıştır
        test_report = test_improved_scraping()
        
        # Hata yakalama testleri
        test_error_handling()
        
        # Rate limiting testi
        test_rate_limiting()
        
        print("\n" + "=" * 50)
        print("✅ Tüm testler tamamlandı!")
        
        # Özet rapor
        if test_report['summary']['success_rate'] >= 80:
            print("🎉 Mükemmel performans!")
        elif test_report['summary']['success_rate'] >= 60:
            print("👍 İyi performans!")
        else:
            print("⚠️ Performans iyileştirme gerekli!")
        
    except Exception as e:
        print(f"\n❌ Test hatası: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
