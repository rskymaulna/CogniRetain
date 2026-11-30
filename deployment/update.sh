#!/usr/bin/env bash
# ==============================================================================
# CogniRetain LMS - Quick Update Script for Production VPS
# Jalankan script ini setiap kali Anda ingin memperbarui aplikasi di VPS:
# ./deployment/update.sh
# ==============================================================================

set -e

APP_DIR="/var/www/cogniretain"

echo "=========================================================="
echo "      Memperbarui Aplikasi CogniRetain LMS di VPS        "
echo "=========================================================="

cd $APP_DIR

# 1. Tarik pembaruan kode terbaru dari Git
echo "[1/4] Mengambil kode terbaru dari repository Git..."
git pull origin main

# 2. Perbarui dependencies Python jika ada library baru
echo "[2/4] Memeriksa & menginstal dependencies Python..."
source $APP_DIR/venv/bin/activate
pip install --upgrade pip
pip install -r $APP_DIR/requirements.txt

# 3. Pastikan izin direktori storage & log tetap aman
echo "[3/4] Menyesuaikan hak akses direktori storage & logs..."
sudo chown -R $USER:www-data $APP_DIR/storage /var/log/cogniretain
sudo chmod -R 775 $APP_DIR/storage /var/log/cogniretain

# 4. Restart service aplikasi
echo "[4/4] Memuat ulang service CogniRetain..."
sudo systemctl restart cogniretain

echo "=========================================================="
echo "  PEMBARUAN BERHASIL DITERAPKAN!                         "
echo "=========================================================="
# Tampilkan status service
sudo systemctl status cogniretain --no-pager
