# 🚀 Hızlı Başlangıç Rehberi

## ⚡ **5 Dakikada Çalıştırma**

### **1. Gereksinimler:**
- Python 3.8+
- Git

### **2. Kurulum:**
```bash
# Projeyi klonlayın
git clone https://github.com/Porcius13/kataloggia.git
cd kataloggia

# Bağımlılıkları yükleyin
pip install -r requirements.txt

# Playwright browser'larını yükleyin
playwright install
```

### **3. Çalıştırma:**
```bash
python app.py
```

### **4. Tarayıcıda Açın:**
```
http://localhost:5000
```

---

## 🎯 **Hızlı Test**

### **Test URL'leri:**
```
https://www.zara.com/tr/kadin/elbiseler-c106
https://www.mango.com/tr/kadin/elbiseler
https://www.bershka.com/tr/kadin/elbiseler
```

### **API Test:**
```bash
python example_usage.py
```

---

## 🌐 **Online Deployment**

### **Render.com (Önerilen):**
1. GitHub repository'nizi bağlayın
2. Otomatik deployment başlar
3. 5-10 dakika sonra siteniz hazır

### **Alternatif Platformlar:**
- **Heroku**: `git push heroku main`
- **Vercel**: `vercel --prod`
- **Railway**: `railway up`

---

## 📊 **Özellikler**

### ✅ **Çalışan Özellikler:**
- 50+ marka desteği
- Akıllı görsel çekme
- Modern web arayüzü
- API desteği
- Toplu URL ekleme

### 🔧 **Teknik Detaylar:**
- Flask backend
- Playwright scraping
- Responsive design
- Headless browser

---

## 🆘 **Sorun Giderme**

### **Yaygın Sorunlar:**

#### **1. Playwright Hatası:**
```bash
playwright install
playwright install-deps
```

#### **2. Port Hatası:**
```bash
# Farklı port deneyin
python app.py --port 5001
```

#### **3. Memory Hatası:**
```bash
# Daha az memory kullanın
export PLAYWRIGHT_BROWSERS_PATH=/tmp/playwright
```

---

## 📞 **Destek**

**GitHub Issues:** https://github.com/Porcius13/kataloggia/issues  
**Dokümantasyon:** README.md

---

*Bu rehber projenin hızlı kurulumu için hazırlanmıştır.* 