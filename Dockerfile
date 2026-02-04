# Erdal Koçyiğit Ayakkabı - AI Müşteri Temsilcisi
FROM python:3.11-slim

# Çalışma dizini
WORKDIR /app

# Sistem bağımlılıkları
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Python bağımlılıkları
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Uygulama kodları
COPY . .

# Data dizinleri
RUN mkdir -p /app/data/chroma_db /app/credentials

# Port
EXPOSE 8000

# Başlatma
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
