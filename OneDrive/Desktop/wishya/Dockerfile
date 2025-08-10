# Python 3.11 slim image kullan
FROM python:3.11-slim

# Çalışma dizinini ayarla
WORKDIR /app

# Gerekli sistem paketlerini yükle
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    curl \
    && wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | apt-key add - \
    && sh -c 'echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google.list' \
    && apt-get update \
    && apt-get install -y \
    google-chrome-stable \
    fonts-ipafont-gothic \
    fonts-wqy-zenhei \
    fonts-thai-tlwg \
    fonts-kacst \
    fonts-freefont-ttf \
    libxss1 \
    xvfb \
    && rm -rf /var/lib/apt/lists/*

# Python bağımlılıklarını kopyala ve yükle
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Playwright'ı yükle ve browser'ları kur
RUN playwright install chromium
RUN playwright install-deps chromium

# Uygulama kodlarını kopyala
COPY . .

# Render için gerekli environment variable'ları ayarla
ENV DISPLAY=:99
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
ENV RENDER=true
ENV FLASK_ENV=production
ENV FLASK_DEBUG=false

# Port 8080'i aç (Render otomatik olarak PORT environment variable'ını ayarlar)
EXPOSE 8080

# Uygulamayı çalıştır
CMD ["python", "app.py"]

