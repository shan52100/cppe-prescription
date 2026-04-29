#!/bin/bash
set -e
exec > /var/log/medivoice-setup.log 2>&1

echo "=== MediVoice EC2 Setup Starting: $(date) ==="

# ── Install Docker ───────────────────────────────────────────────────────────
yum update -y
yum install -y docker git curl

systemctl start docker
systemctl enable docker
usermod -a -G docker ec2-user

# ── Install Docker Compose v2 ────────────────────────────────────────────────
COMPOSE_VERSION="2.24.0"
mkdir -p /usr/local/lib/docker/cli-plugins
curl -sSL "https://github.com/docker/compose/releases/download/v${COMPOSE_VERSION}/docker-compose-linux-x86_64" \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

# Symlink for convenience
ln -sf /usr/local/lib/docker/cli-plugins/docker-compose /usr/local/bin/docker-compose

echo "Docker Compose version: $(docker compose version)"

# ── Install Cloudflared (HTTPS tunnel) ───────────────────────────────────────
curl -sSL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 \
  -o /usr/local/bin/cloudflared
chmod +x /usr/local/bin/cloudflared

# ── Clone app ────────────────────────────────────────────────────────────────
mkdir -p /app
chown ec2-user:ec2-user /app
cd /app
git clone https://github.com/shan52100/cppe-prescription.git . || true

# ── Write .env.local from environment ────────────────────────────────────────
# NOTE: These values are injected by the deploy workflow via GitHub Secrets
# For manual launch, set these shell variables before running this script
cat > /app/backend/.env.local << ENVEOF
AWS_REGION=${AWS_REGION:-us-east-1}
AWS_ACCESS_KEY_ID=${APP_AWS_ACCESS_KEY_ID}
AWS_SECRET_ACCESS_KEY=${APP_AWS_SECRET_ACCESS_KEY}
S3_BUCKET_NAME=${S3_BUCKET_NAME}
DYNAMODB_TABLE_NAME=${DYNAMODB_TABLE_NAME}
OCR_MODE=groq
GROQ_API_KEY=${GROQ_API_KEY}
CEREBRAS_API_KEY=${CEREBRAS_API_KEY}
DEEPGRAM_API_KEY=${DEEPGRAM_API_KEY}
CARTESIA_API_KEY=${CARTESIA_API_KEY}
ANAM_API_KEY=${ANAM_API_KEY}
ANAM_VOICE_ID=${ANAM_VOICE_ID}
LIVEKIT_URL=${LIVEKIT_URL}
LIVEKIT_API_KEY=${LIVEKIT_API_KEY}
LIVEKIT_API_SECRET=${LIVEKIT_API_SECRET}
PORT=8000
CORS_ORIGINS=*
ENVEOF

chown ec2-user:ec2-user /app/backend/.env.local
chmod 600 /app/backend/.env.local

# ── Build and start Docker Compose stack ─────────────────────────────────────
cd /app
docker compose up -d --build

echo "=== Waiting for services to be healthy ==="
sleep 30
docker compose ps

# ── Start Cloudflare tunnel for HTTPS ────────────────────────────────────────
# Run as ec2-user in background, write URL to file
sudo -u ec2-user bash -c '
  nohup cloudflared tunnel --url http://localhost:80 \
    > /home/ec2-user/cloudflared.log 2>&1 &
  echo $! > /home/ec2-user/cloudflared.pid
'

# Wait for tunnel URL
sleep 15
TUNNEL_URL=$(grep -oP "https://[a-z0-9-]+\.trycloudflare\.com" /home/ec2-user/cloudflared.log | head -1)

echo "=== MediVoice Deployment Complete: $(date) ==="
echo "=== Public HTTPS URL: ${TUNNEL_URL} ==="
echo "=== Grafana: http://$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4):3000 ==="
echo "=== Frontend: ${TUNNEL_URL} ==="
echo "=== API Docs: ${TUNNEL_URL}/api/docs ==="
