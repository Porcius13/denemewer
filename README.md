# Favit - E-Ticaret Ürün Kataloğu

Favit, farklı e-ticaret sitelerinden ürün bilgilerini (başlık, fiyat, görsel, marka) otomatik olarak çekip web arayüzünde listeleyen modern bir ürün kataloğu sistemidir.

## ⭐ Özellikler

### Desteklenen Markalar
- **Türk Markaları**: Koton, LTB Jeans, Colin's, Defacto, Boyner, Superstep, Çatı Uniform, Mavi, Penti, Kigili
- **Uluslararası Markalar**: Zara, Bershka, Mango, Oysho, Stradivarius, Pull&Bear, H&M, LC Waikiki
- **Spor Markaları**: Adidas, Nike
- **E-ticaret Platformları**: Trendyol
- **Lüks Markalar**: Vakko, Beymen, Net-a-Porter, Farfetch
- **Global Markalar**: ASOS, Zalando, Uniqlo, Gap, Old Navy, Banana Republic, Tommy Hilfiger, Calvin Klein, Levi's, Wrangler, Diesel, Guess
- **Fransız Markaları**: Esprit, Benetton, Sandro, Maje, Claudie Pierlot, Comptoir des Cotonniers, Promod, Jennyfer, Pimkie, Etam, Cache Cache, Devred, Camaieu, Kiabi

### Çekilen Bilgiler
- ✅ Ürün başlığı
- ✅ Fiyat bilgisi
- ✅ Ürün görseli
- ✅ Marka bilgisi
- ✅ Ürün URL'si

### Web Arayüzü Özellikleri
- 🎨 Modern ve responsive tasarım
- 📱 Mobil uyumlu
- ➕ Kompakt URL ekleme
- 📝 Toplu URL ekleme (her satıra bir URL)
- 🗑️ Ürün silme
- 🔗 Orijinal ürün sayfasına link
- ⚡ Hızlandırılmış işlem

### API Endpoints
- `POST /api/scrape` - Ürün çekme
- `GET /api/products` - Tüm ürünleri listeleme
- `POST /api/clear` - Tüm ürünleri silme

## 🛠️ Kurulum

### Gereksinimler
- Python 3.8+
- Playwright
- Flask

### Adım 1: Bağımlılıkları Yükleyin
```bash
pip install -r requirements.txt
```

### Adım 2: Playwright Browser'larını Yükleyin
```bash
playwright install
```

### Adım 3: Uygulamayı Çalıştırın
```bash
python app.py
```

Uygulama http://localhost:5000 adresinde çalışacaktır.

## 📖 Kullanım

### Web Arayüzü
1. Tarayıcınızda http://localhost:5000 adresine gidin
2. Ürün URL'sini girin ve "Ekle" butonuna tıklayın
3. Veya toplu ekleme için her satıra bir URL yazın

### API Kullanımı

#### Ürün Çekme
```bash
curl -X POST http://localhost:5000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.zara.com/tr/..."}'
```

#### Tüm Ürünleri Listeleme
```bash
curl http://localhost:5000/api/products
```

#### Tüm Ürünleri Silme
```bash
curl -X POST http://localhost:5000/api/clear
```

## 🔧 Teknik Detaylar

### Kullanılan Teknolojiler
- **Flask**: Web framework
- **Playwright**: Modern web scraping
- **Selenium**: Alternatif scraper
- **BeautifulSoup4**: HTML parsing

### Bot Koruması Aşma
- Stealth script'ler
- Gerçekçi user agent
- Türkçe locale ayarları
- Gelişmiş HTTP headers

### Çoklu Selector Desteği
Her site için farklı CSS selector'ları denenir:
- Başlık: `h1`, `title`, `[data-testid="product-detail-name"]`
- Fiyat: `.price`, `[class*="price"]`, regex pattern'ler
- Görsel: `img[src*=".jpg"]`, `img[src*=".webp"]`

## 🚀 Deployment

### Heroku
```bash
git push heroku main
```

### Docker
```bash
docker build -t ecommerce-scraper .
docker run -p 5000:5000 ecommerce-scraper
```

### Vercel
```bash
vercel --prod
```

## 📝 Örnek Kullanım

### Desteklenen URL Formatları
```
https://www.zara.com/tr/...
https://www.mango.com/tr/...
https://www.bershka.com/tr/...
https://www.boyner.com.tr/...
https://www.koton.com/...
https://www.trendyol.com/...
```

### Toplu Ekleme Örneği
```
https://www.zara.com/tr/kadin/elbiseler-c106
https://www.mango.com/tr/kadin/elbiseler
https://www.bershka.com/tr/kadin/elbiseler
https://www.boyner.com.tr/kadin/elbiseler
```

## ⚠️ Yasal Uyarı

Bu araç sadece eğitim ve kişisel kullanım amaçlıdır. Kullanım öncesi ilgili sitelerin kullanım şartlarını kontrol ediniz.

## 🤝 Katkıda Bulunma

1. Fork edin
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Commit edin (`git commit -m 'Add amazing feature'`)
4. Push edin (`git push origin feature/amazing-feature`)
5. Pull Request oluşturun

## 📄 Lisans

Bu proje MIT lisansı altında lisanslanmıştır.

## 📞 İletişim

Sorularınız için issue açabilir veya pull request gönderebilirsiniz.