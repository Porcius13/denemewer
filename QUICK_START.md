# Favit - Hızlı Başlangıç

## 🚀 Favit Nedir?

**Favit**, e-ticaret sitelerinden ürün bilgilerini otomatik olarak çekip kişisel kataloğunuzda toplayan modern bir web uygulamasıdır.

## ⚡ Hızlı Kurulum

### 1. Gereksinimler
```bash
# Python 3.8+ gerekli
python --version
```

### 2. Bağımlılıkları Yükleyin
```bash
pip install -r requirements.txt
playwright install
```

### 3. Çalıştırın
```bash
python app.py
```

### 4. Tarayıcıda Açın
```
http://localhost:5000
```

## 🎯 Hızlı Kullanım

### Tek Ürün Ekleme
1. Ürün URL'sini kopyalayın
2. Favit'te "Add" butonuna tıklayın
3. Ürün otomatik olarak kataloğunuza eklenir

### Toplu Ekleme
1. Her satıra bir URL yazın
2. "Toplu Ekle" butonuna tıklayın
3. Tüm ürünler aynı anda eklenir

## 📱 Mobil Kullanım
- Mobil cihazlarda URL yapıştırma desteği
- Touch-friendly arayüz
- Responsive tasarım

## 🔧 API Kullanımı
```bash
# Ürün çekme
curl -X POST http://localhost:5000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.zara.com/tr/..."}'

# Ürünleri listeleme
curl http://localhost:5000/api/products
```

## 🌐 Online Deployment
1. GitHub'a push edin
2. Render.com'da deploy edin
3. Otomatik SSL alın

## ⭐ Desteklenen Siteler
- Zara, Mango, Bershka
- H&M, LC Waikiki
- Trendyol, Boyner
- 50+ marka desteği

---
**Favit** - Modern ürün kataloğu sistemi 