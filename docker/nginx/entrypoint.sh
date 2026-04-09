#!/bin/sh
set -e

if [ -z "$NGINX_USER" ] || [ -z "$NGINX_PASSWORD" ]; then
  echo "ERROR: NGINX_USER and NGINX_PASSWORD must be set." >&2
  exit 1
fi

htpasswd -bc /etc/nginx/.htpasswd "$NGINX_USER" "$NGINX_PASSWORD"

exec nginx -g "daemon off;"
