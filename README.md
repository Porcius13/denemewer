# Kataloggia - Ürün Kataloğu

Popüler Türk markalarının (Zara, Mango, H&M vb.) ürünlerini otomatik olarak çekip kataloglayan modern web uygulaması.

## Özellikler

- 🛍️ **Çoklu Site Desteği**: Zara, Mango, H&M ve diğer popüler markalar
- 🔄 **Akıllı Scraping**: Site bazlı selector havuzu ve fallback sistemi
- 🎨 **Modern UI**: Responsive ve güzel tasarım
- ✨ **Otomatik Veri Temizleme**: Fiyat formatı, başlık büyük harf
- 🗑️ **Ürün Yönetimi**: Ekleme, silme, toplu silme
- 📱 **Mobil Uyumlu**: Tüm cihazlarda mükemmel görünüm

## Kurulum

1. **Gereksinimleri yükleyin:**
```bash
pip install -r requirements.txt
```

2. **Playwright tarayıcılarını yükleyin:**
```bash
playwright install chromium
```

3. **Uygulamayı çalıştırın:**
```bash
python app.py
```

4. **Tarayıcıda açın:**
```
http://localhost:5000
```

## Kullanım

1. Ürün linkini form alanına yapıştırın
2. "Ürün Ekle" butonuna tıklayın
3. Ürün otomatik olarak kataloğa eklenir
4. Ürünleri tek tek veya toplu olarak silebilirsiniz

## Desteklenen Siteler

- **Zara**: zara.com
- **Mango**: mango.com  
- **H&M**: hm.com
- **Diğer**: Otomatik selector tespiti

## Teknik Detaylar

- **Backend**: Flask + Playwright
- **Frontend**: Modern HTML/CSS
- **Veri Saklama**: Flask Session
- **Hata Yönetimi**: Kapsamlı logging ve fallback sistemi

## Geliştirme

Proje modüler yapıda tasarlanmıştır:

- `app.py`: Flask web uygulaması
- `scraper.py`: Scraping motoru ve site selector'ları
- `templates/index.html`: Modern UI template

## Lisans

MIT License