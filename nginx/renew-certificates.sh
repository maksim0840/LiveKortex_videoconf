#!/bin/sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$project_dir"

docker run --rm \
  -v "$project_dir/nginx/certbot/conf:/etc/letsencrypt" \
  -v "$project_dir/nginx/certbot/www:/var/www/certbot" \
  certbot/certbot:latest renew --webroot -w /var/www/certbot --quiet

docker compose --env-file .env -f docker-compose.yml exec -T nginx nginx -t
docker compose --env-file .env -f docker-compose.yml exec -T nginx nginx -s reload
