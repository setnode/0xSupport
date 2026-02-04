#!/bin/bash

# ============================================
# AI Müşteri Temsilcisi - VDS Kurulum Scripti
# Erdal Koçyiğit Ayakkabı
# ============================================

set -e

echo "🚀 AI Müşteri Temsilcisi VDS Kurulumu Başlıyor..."

# Renk kodları
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Fonksiyonlar
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 1. Sistem güncellemesi
log_info "Sistem güncelleniyor..."
sudo apt update && sudo apt upgrade -y

# 2. Docker kurulumu
if ! command -v docker &> /dev/null; then
    log_info "Docker kuruluyor..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh
    sudo usermod -aG docker $USER
    rm get-docker.sh
else
    log_info "Docker zaten kurulu."
fi

# 3. Docker Compose kurulumu
if ! command -v docker-compose &> /dev/null; then
    log_info "Docker Compose kuruluyor..."
    sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
else
    log_info "Docker Compose zaten kurulu."
fi

# 4. Proje dizini oluştur
PROJECT_DIR="/opt/ai-customer-service"
log_info "Proje dizini oluşturuluyor: $PROJECT_DIR"
sudo mkdir -p $PROJECT_DIR
sudo chown -R $USER:$USER $PROJECT_DIR

# 5. Git kurulumu (eğer yoksa)
if ! command -v git &> /dev/null; then
    log_info "Git kuruluyor..."
    sudo apt install -y git
fi

# 6. Güvenlik duvarı ayarları
log_info "Firewall ayarlanıyor..."
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp
sudo ufw --force enable

# 7. Dizinleri oluştur
log_info "Veri dizinleri oluşturuluyor..."
mkdir -p $PROJECT_DIR/data/chroma_db
mkdir -p $PROJECT_DIR/credentials
mkdir -p $PROJECT_DIR/logs

# 8. .env dosyası kontrol
if [ ! -f "$PROJECT_DIR/.env" ]; then
    log_warn ".env dosyası bulunamadı. Örnek dosya kopyalanıyor..."
    if [ -f "$PROJECT_DIR/.env.example" ]; then
        cp $PROJECT_DIR/.env.example $PROJECT_DIR/.env
        log_warn "Lütfen .env dosyasını düzenleyin: nano $PROJECT_DIR/.env"
    fi
fi

# 9. SSL sertifikası (Let's Encrypt) - Opsiyonel
read -p "SSL sertifikası kurmak ister misiniz? (y/n): " install_ssl
if [ "$install_ssl" = "y" ]; then
    log_info "Certbot kuruluyor..."
    sudo apt install -y certbot
    read -p "Domain adınızı girin: " domain_name
    sudo certbot certonly --standalone -d $domain_name
    log_info "SSL sertifikası kuruldu!"
fi

# 10. Servisi başlat
log_info "Docker servisleri başlatılıyor..."
cd $PROJECT_DIR
docker-compose up -d --build

# 11. Telegram webhook ayarla (opsiyonel)
read -p "Telegram webhook ayarlamak ister misiniz? (y/n): " setup_telegram
if [ "$setup_telegram" = "y" ]; then
    read -p "Telegram Bot Token: " bot_token
    read -p "Webhook URL (https://yourdomain.com/api/telegram/webhook): " webhook_url
    curl "https://api.telegram.org/bot${bot_token}/setWebhook?url=${webhook_url}"
    log_info "Telegram webhook ayarlandı!"
fi

# 12. Knowledge base güncelle
log_info "Knowledge base güncelleniyor..."
sleep 5  # API'nin başlamasını bekle
curl -X POST http://localhost:8000/api/knowledge-base/update

echo ""
echo "============================================"
echo -e "${GREEN}✅ Kurulum Tamamlandı!${NC}"
echo "============================================"
echo ""
echo "📍 API adresi: http://localhost:8000"
echo "📍 Health check: http://localhost:8000/health"
echo ""
echo "Yararlı komutlar:"
echo "  docker-compose logs -f api  # Logları izle"
echo "  docker-compose restart      # Yeniden başlat"
echo "  docker-compose down         # Durdur"
echo ""
log_info "Kurulum tamamlandı!"
