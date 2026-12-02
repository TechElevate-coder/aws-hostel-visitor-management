#!/bin/bash
# EC2 user data for the Launch Template.
# Runs on first boot of every instance the Auto Scaling group launches.
# Edit the three variables below, then paste into the launch template "User data" field.
set -euxo pipefail

REPO_URL="https://github.com/TechElevate-coder/aws-hostel-visitor-management.git"
PARAM_PREFIX="/hostel/prod"          # Parameter Store path used in docs/deployment-guide.md
REGION="eu-west-1"

dnf install -y nginx git python3 python3-pip
useradd --system --home /opt/hostel --shell /sbin/nologin hostel || true

git clone "$REPO_URL" /opt/hostel
python3 -m venv /opt/hostel/venv
/opt/hostel/venv/bin/pip install -r /opt/hostel/app/requirements.txt

# --- Read configuration from Parameter Store (instance role grants read-only access) ---
get_param() {
  aws ssm get-parameter --region "$REGION" --name "$PARAM_PREFIX/$1" --with-decryption \
    --query 'Parameter.Value' --output text
}

TOKEN=$(curl -sX PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 300")
INSTANCE_ID=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id)

cat > /etc/hostel.env <<ENV
SECRET_KEY=$(get_param secret_key)
STATIC_BASE_URL=$(get_param static_base_url)
DATABASE_PATH=/var/lib/hostel/visitors.db
INSTANCE_ID=$INSTANCE_ID
ENV
chmod 640 /etc/hostel.env
chown root:hostel /etc/hostel.env

mkdir -p /var/lib/hostel && chown hostel:hostel /var/lib/hostel
chown -R hostel:hostel /opt/hostel

cp /opt/hostel/deploy/hostel.service /etc/systemd/system/hostel.service
cp /opt/hostel/deploy/nginx.conf /etc/nginx/conf.d/hostel.conf
rm -f /etc/nginx/conf.d/default.conf

systemctl daemon-reload
systemctl enable --now hostel
systemctl enable --now nginx
