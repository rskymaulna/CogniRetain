#!/usr/bin/env bash
# ==============================================================================
# CogniRetain LMS - Automated VPS Setup Script for Ubuntu 22.04 / 24.04 LTS
# ==============================================================================

set -e

echo "=========================================================="
echo "   Memulai Instalasi & Konfigurasi CogniRetain LMS VPS   "
echo "=========================================================="

# 1. Update OS Packages
echo "[1/8] Memperbarui paket sistem..."
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip python3-venv python3-dev \
    build-essential libpq-dev postgresql postgresql-contrib \
    nginx curl git ufw fail2ban certbot python3-certbot-nginx

# 2. Setup SWAP Memory (Penting untuk IndoBERT NLP jika RAM VPS 2GB)
if [ $(swapon --show | wc -l) -le 1 ]; then
    echo "[2/8] Mengaktifkan SWAP Memory 4GB (mencegah Out-Of-Memory saat memuat IndoBERT)..."
    sudo fallocate -l 4G /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
    echo "SWAP 4GB berhasil diaktifkan!"
else
    echo "[2/8] SWAP Memory sudah ada, melewati langkah ini."
fi

# 3. Setup Direktori Aplikasi
APP_DIR="/var/www/cogniretain"
echo "[3/8] Menyiapkan direktori aplikasi di $APP_DIR..."
sudo mkdir -p $APP_DIR /var/log/cogniretain
sudo chown -R $USER:www-data $APP_DIR /var/log/cogniretain
sudo chmod -R 775 /var/log/cogniretain

# 4. Setup Python Virtual Environment & Dependencies
echo "[4/8] Menyiapkan Python Virtual Environment..."
if [ ! -d "$APP_DIR/venv" ]; then
    python3 -m venv $APP_DIR/venv
fi

source $APP_DIR/venv/bin/activate
pip install --upgrade pip

echo "Menginstal PyTorch (CPU version)..."
pip install torch --index-url https://download.pytorch.org/whl/cpu

if [ -f "$APP_DIR/requirements.txt" ]; then
    echo "Menginstal requirements aplikasi..."
    pip install -r $APP_DIR/requirements.txt
fi

# 5. Setup PostgreSQL Database
echo "[5/8] Mengonfigurasi PostgreSQL..."
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Buat user dan database jika belum ada
DB_USER="cogni_user"
DB_PASS="PasswordKuatCogni2026!"
DB_NAME="cogniretain_db"

sudo -u postgres psql -tc "SELECT 1 FROM pg_user WHERE usename = '$DB_USER'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE USER $DB_USER WITH PASSWORD '$DB_PASS';"

sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname = '$DB_NAME'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE DATABASE $DB_NAME OWNER $DB_USER;"

sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;"

echo "Database '$DB_NAME' dan user '$DB_USER' siap digunakan!"

# 6. Konfigurasi Systemd Service
echo "[6/8] Memasang Systemd Service..."
if [ -f "$APP_DIR/deployment/systemd/cogniretain.service" ]; then
    sudo cp $APP_DIR/deployment/systemd/cogniretain.service /etc/systemd/system/cogniretain.service
    # Update username di file service sesuai user aktif saat ini
    sudo sed -i "s/User=ubuntu/User=$USER/g" /etc/systemd/system/cogniretain.service
    sudo systemctl daemon-reload
    sudo systemctl enable cogniretain
    echo "Systemd service 'cogniretain' berhasil didaftarkan!"
fi

# 7. Konfigurasi Nginx
echo "[7/8] Menyiapkan Nginx Reverse Proxy..."
if [ -f "$APP_DIR/deployment/nginx/cogniretain.conf" ]; then
    sudo cp $APP_DIR/deployment/nginx/cogniretain.conf /etc/nginx/sites-available/cogniretain
    sudo ln -sf /etc/nginx/sites-available/cogniretain /etc/nginx/sites-enabled/
    sudo rm -f /etc/nginx/sites-enabled/default
    sudo nginx -t && sudo systemctl reload nginx
    echo "Nginx berhasil dikonfigurasi!"
fi

# 8. Firewall (UFW)
echo "[8/8] Mengaktifkan Firewall UFW..."
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw --force enable

echo "=========================================================="
echo "   INSTALASI SELESAI!                                     "
echo "=========================================================="
echo "Langkah selanjutnya:"
echo "1. Pastikan file kode & model IndoBERT sudah ada di: $APP_DIR"
echo "2. Salin .env.example ke .env dan isi API Key Anda: cp $APP_DIR/.env.example $APP_DIR/.env"
echo "3. Jalankan service: sudo systemctl restart cogniretain"
echo "4. Cek status service: sudo systemctl status cogniretain"
echo "5. Pasang SSL gratis (jika sudah punya domain): sudo certbot --nginx -d yourdomain.com"
echo "=========================================================="
