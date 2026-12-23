#!/bin/bash
# HourGlass deployment script — run as root on a fresh Ubuntu 22.04 or 24.04 server
# Usage: sudo bash deploy_hourglass.sh

set -e

echo "=== HourGlass Deployment ==="
echo ""

# ── System dependencies ──
echo "[1/6] Installing system packages..."
apt-get update -qq
apt-get install -y -qq python3 python3-pip python3-venv nginx certbot python3-certbot-nginx

# ── App user and directory ──
echo "[2/6] Creating app user and directory..."
id -u hourglass &>/dev/null || useradd -m -s /bin/bash hourglass
mkdir -p /home/hourglass/app
cp -r . /home/hourglass/app/website/
chown -R hourglass:hourglass /home/hourglass/app

# ── Python dependencies ──
echo "[3/6] Installing Python packages..."
cd /home/hourglass/app/website
sudo -u hourglass pip3 install -r requirements.txt

# ── Playwright browsers ──
echo "[4/6] Installing Chromium for Playwright (this takes 3-5 minutes)..."
sudo -u hourglass python3 -m playwright install chromium

# ── Generate secret ──
echo "[5/6] Setting up secrets..."
SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
echo "HOURGLASS_SECRET=$SECRET" > /home/hourglass/app/website/.env
chown hourglass:hourglass /home/hourglass/app/website/.env
chmod 600 /home/hourglass/app/website/.env
echo "Secret generated and saved to .env"

# ── systemd service ──
echo "[6/6] Setting up systemd + nginx..."
cp /home/hourglass/app/website/hourglass.service /etc/systemd/system/
sed -i "s/change-me-to-a-random-string/$SECRET/" /etc/systemd/system/hourglass.service
systemctl daemon-reload
systemctl enable hourglass
systemctl restart hourglass

cp /home/hourglass/app/website/nginx_hourglass.conf /etc/nginx/sites-available/hourglass
ln -sf /etc/nginx/sites-available/hourglass /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

echo ""
echo "=== Deployment Complete ==="
echo ""
echo "Next steps:"
echo "1. Point whoneedsher.lol DNS A record to this server's IP: $(curl -s ifconfig.me)"
echo "2. Run: sudo certbot --nginx -d whoneedsher.lol"
echo "3. Generate license keys: cd /home/hourglass/app/website && python3 license_manager.py generate client@email.com 10"
echo "4. Test: https://whoneedsher.lol"
