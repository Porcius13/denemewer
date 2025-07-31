# 🛍️ Kataloggia - Ürün Kataloğu

**Farklı e-ticaret sitelerinden ürün bilgilerini otomatik olarak çekip bir web arayüzünde listeleyen akıllı sistem.**

## ✨ Özellikler

### 🎯 **Temel Özellikler**
- **Otomatik Scraping**: 50+ e-ticaret sitesinden ürün bilgileri
- **Akıllı Görsel Çekme**: Gelişmiş algoritma ile doğru ürün görselleri
- **Mobil Optimizasyon**: Mobil cihazlarda mükemmel deneyim
- **Kalıcı Veri Saklama**: Ürünler JSON dosyasında saklanır
- **Toplu URL Ekleme**: Birden fazla ürünü tek seferde ekleme
- **API Desteği**: Programatik erişim için REST API

### 📱 **Mobil Özellikler**
- **Touch-Friendly**: Dokunmatik ekranlar için optimize
- **URL Yapıştırma**: Mobil cihazlarda sorunsuz URL yapıştırma
- **Responsive Design**: Tüm ekran boyutlarında mükemmel görünüm
- **iOS/Android Uyumlu**: Her mobil platformda çalışır

### 🎨 **UI/UX Özellikleri**
- **Elegant Dark Theme**: Modern ve şık tasarım
- **Glassmorphism**: Cam efekti ile modern görünüm
- **Hover Animations**: Etkileşimli animasyonlar
- **Loading States**: İşlem sırasında görsel geri bildirim

## 🚀 Desteklenen Siteler

### **Türkiye E-ticaret**
- Zara, Mango, Bershka, Pull&Bear
- H&M, LC Waikiki, Trendyol
- Boyner, Beymen, Vakko
- Koton, Defacto, Colin's
- Mavi, Kigili, Jack & Jones

### **Uluslararası Markalar**
- Adidas, Nike, Tommy Hilfiger
- Calvin Klein, Levi's, Diesel
- Gap, Uniqlo, ASOS, Zalando
- Net-a-Porter, Farfetch

### **Fransız Moda**
- Sandro, Maje, Claudie Pierlot
- Comptoir des Cotonniers
- Promod, Jennyfer, Pimkie

## 🛠️ Teknik Detaylar

### **Backend Teknolojileri**
- **Flask**: Python web framework
- **Playwright**: Modern browser automation
- **Async/Await**: Yüksek performanslı scraping
- **JSON Storage**: Kalıcı veri saklama

### **Frontend Teknolojileri**
- **HTML5/CSS3**: Modern web standartları
- **Vanilla JavaScript**: Hafif ve hızlı
- **CSS Grid/Flexbox**: Responsive layout
- **CSS Animations**: Smooth transitions

### **Deployment**
- **Render.com**: Ücretsiz hosting
- **Gunicorn**: Production WSGI server
- **Headless Browser**: Server-side rendering

## 📦 Kurulum

### **Gereksinimler**
```bash
Python 3.9+
Playwright
Flask
```

### **Hızlı Kurulum**
```bash
# 1. Repository'yi klonlayın
git clone https://github.com/Porcius13/kataloggia.git
cd kataloggia

# 2. Virtual environment oluşturun
python -m venv venv
source venv/bin/activate  # Linux/Mac
# veya
venv\Scripts\activate  # Windows

# 3. Bağımlılıkları yükleyin
pip install -r requirements.txt

# 4. Playwright'ı kurun
playwright install chromium

# 5. Uygulamayı çalıştırın
python app.py
```

### **Docker ile Kurulum**
```bash
# Dockerfile ile
docker build -t kataloggia .
docker run -p 5000:5000 kataloggia
```

## 🌐 Kullanım

### **Web Arayüzü**
1. `http://localhost:5000` adresine gidin
2. Ürün URL'sini girin veya toplu URL'ler ekleyin
3. "Ürün Ekle" butonuna tıklayın
4. Ürünler otomatik olarak çekilip listelenecek

### **API Kullanımı**
```python
import requests

# Ürün ekleme
response = requests.post('http://localhost:5000/api/scrape', 
    json={'url': 'https://www.zara.com/tr/...'})

# Tüm ürünleri getirme
products = requests.get('http://localhost:5000/api/products').json()

# Tüm ürünleri silme
requests.post('http://localhost:5000/api/clear')
```

### **Python Script Örneği**
```python
# example_usage.py dosyasını inceleyin
python example_usage.py
```

## 🚀 Deployment

### **Render.com (Önerilen)**
1. GitHub repository'nizi Render'a bağlayın
2. `render.yaml` dosyası otomatik olarak yapılandırmayı sağlar
3. Deploy butonuna tıklayın

### **Vercel**
```bash
# vercel.json dosyası ile
vercel --prod
```

### **Heroku**
```bash
# Procfile ile
heroku create
git push heroku main
```

### **Railway**
```bash
# Railway CLI ile
railway login
railway init
railway up
```

## 🔧 Konfigürasyon

### **Environment Variables**
```bash
PORT=5000                    # Port numarası
FLASK_ENV=development        # Debug mode
RENDER=true                  # Render.com deployment
DISPLAY=:99                 # Headless display
PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
```

### **Özelleştirme**
- `BRANDS` listesini `app.py`'de düzenleyin
- CSS stillerini `templates/index.html`'de değiştirin
- Scraping selectors'ları `scrape_product` fonksiyonunda güncelleyin

## 📊 API Endpoints

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/` | GET | Ana sayfa |
| `/` | POST | Ürün ekleme |
| `/delete/<id>` | POST | Ürün silme |
| `/api/scrape` | POST | API ürün ekleme |
| `/api/products` | GET | Tüm ürünleri getir |
| `/api/clear` | POST | Tüm ürünleri sil |

## 🐛 Sorun Giderme

### **Yaygın Sorunlar**

#### **1. Scraping Hatası**
```bash
# Debug mode'u açın
export FLASK_ENV=development
python app.py
```

#### **2. Mobil URL Yapıştırma**
- Font boyutu 16px olarak ayarlandı
- Touch events eklendi
- iOS Safari uyumluluğu sağlandı

#### **3. Görsel Çekme Sorunu**
- Gelişmiş filtreleme algoritması
- Site-specific selectors
- Boyut kontrolü

#### **4. Deployment Hatası**
```bash
# Render için headless mode
export RENDER=true
export DISPLAY=:99
```

## 🔮 Gelecek Özellikler

### **Planlanan Geliştirmeler**
- [ ] **Kullanıcı Hesapları**: Kişisel kataloglar
- [ ] **Veritabanı Entegrasyonu**: PostgreSQL/MongoDB
- [ ] **Kategori Sistemi**: Ürün kategorileri
- [ ] **Filtreleme**: Fiyat, marka, kategori filtreleri
- [ ] **Arama**: Ürün arama özelliği
- [ ] **Export**: PDF/Excel export
- [ ] **Notifications**: Fiyat değişikliği bildirimleri
- [ ] **Analytics**: Kullanım istatistikleri

### **Teknik İyileştirmeler**
- [ ] **Caching**: Redis cache sistemi
- [ ] **Rate Limiting**: API rate limiting
- [ ] **Authentication**: JWT token sistemi
- [ ] **WebSocket**: Real-time updates
- [ ] **PWA**: Progressive Web App

## 🤝 Katkıda Bulunma

1. Fork yapın
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Commit yapın (`git commit -m 'Add amazing feature'`)
4. Push yapın (`git push origin feature/amazing-feature`)
5. Pull Request oluşturun

## 📄 Lisans

Bu proje MIT lisansı altında lisanslanmıştır. Detaylar için `LICENSE` dosyasına bakın.

## 📞 İletişim

- **GitHub**: [@Porcius13](https://github.com/Porcius13)
- **Repository**: [kataloggia](https://github.com/Porcius13/kataloggia)

## 🙏 Teşekkürler

- **Playwright**: Modern browser automation
- **Flask**: Python web framework
- **Render.com**: Ücretsiz hosting
- **GitHub**: Version control ve hosting

---

**⭐ Bu projeyi beğendiyseniz yıldız vermeyi unutmayın!**