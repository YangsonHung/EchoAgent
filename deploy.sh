#!/usr/bin/env bash
set -Eeuo pipefail

# EchoAgent one-click deployment script.
# Usage:
#   PUBLIC_HOST=your.domain.com SITE_SCHEME=https ./deploy.sh
#
# Optional env vars:
#   SERVER_NAME                Nginx server_name, defaults to PUBLIC_HOST
#   VITE_API_BASE_URL          Frontend API base URL, defaults to "${SITE_SCHEME}://${PUBLIC_HOST}"
#   FRONTEND_WEB_ROOT          Frontend publish directory, default /var/www/echoagent/frontend/dist
#   NGINX_SITE_CONF            Nginx conf path, default /etc/nginx/conf.d/echoagent.conf
#   SKIP_NGINX=1               Skip writing/reloading nginx

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="${SCRIPT_DIR}"
BACKEND_DIR="${ROOT_DIR}/backend"
FRONTEND_DIR="${ROOT_DIR}/frontend"
BACKEND_ENV_EXAMPLE="${BACKEND_DIR}/.env.docker.example"
BACKEND_ENV_FILE="${BACKEND_DIR}/.env.docker"
FRONTEND_ENV_PROD_LOCAL_FILE="${FRONTEND_DIR}/.env.production.local"

detect_primary_ip() {
  if command -v hostname >/dev/null 2>&1; then
    local ip
    ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
    if [[ -n "${ip}" ]]; then
      printf '%s\n' "${ip}"
      return 0
    fi
  fi

  if command -v ip >/dev/null 2>&1; then
    local routed_ip
    routed_ip="$(
      ip -4 route get 1.1.1.1 2>/dev/null \
        | awk '{for (i=1; i<=NF; i++) if ($i == "src") { print $(i+1); exit }}'
    )"
    if [[ -n "${routed_ip}" ]]; then
      printf '%s\n' "${routed_ip}"
      return 0
    fi
  fi

  return 1
}

PUBLIC_HOST="${PUBLIC_HOST:-}"
if [[ -z "${PUBLIC_HOST}" ]]; then
  PUBLIC_HOST="$(detect_primary_ip || true)"
fi
PUBLIC_HOST="${PUBLIC_HOST:-127.0.0.1}"
SITE_SCHEME="${SITE_SCHEME:-http}"
SERVER_NAME="${SERVER_NAME:-${PUBLIC_HOST}}"
VITE_API_BASE_URL="${VITE_API_BASE_URL:-${SITE_SCHEME}://${PUBLIC_HOST}}"
FRONTEND_WEB_ROOT="${FRONTEND_WEB_ROOT:-/var/www/echoagent/frontend/dist}"
NGINX_SITE_CONF="${NGINX_SITE_CONF:-/etc/nginx/conf.d/echoagent.conf}"
SKIP_NGINX="${SKIP_NGINX:-0}"

log() {
  printf '[deploy] %s\n' "$*"
}

warn() {
  printf '[deploy][warn] %s\n' "$*" >&2
}

fail() {
  printf '[deploy][error] %s\n' "$*" >&2
  exit 1
}

need_cmd() {
  local cmd="$1"
  command -v "${cmd}" >/dev/null 2>&1 || fail "Missing command: ${cmd}"
}

generate_secret() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 32
    return 0
  fi

  tr -dc 'A-Za-z0-9' </dev/urandom | head -c 64
}

ensure_auth_secret() {
  local current_secret
  current_secret="$(grep -E '^AUTH__SECRET=' "${BACKEND_ENV_FILE}" | tail -n 1 | cut -d '=' -f 2- || true)"

  if [[ -n "${current_secret}" && "${current_secret}" != "change-me-in-production-32-chars" ]]; then
    return 0
  fi

  local new_secret
  new_secret="$(generate_secret)"

  local tmp_file
  tmp_file="$(mktemp)"

  awk -v secret="${new_secret}" '
    BEGIN { replaced = 0 }
    /^AUTH__SECRET=/ && replaced == 0 {
      print "AUTH__SECRET=" secret
      replaced = 1
      next
    }
    { print }
    END {
      if (replaced == 0) {
        print "AUTH__SECRET=" secret
      }
    }
  ' "${BACKEND_ENV_FILE}" >"${tmp_file}"

  mv "${tmp_file}" "${BACKEND_ENV_FILE}"
  log "Generated AUTH__SECRET in ${BACKEND_ENV_FILE}"
}

run_as_root() {
  if [[ "$(id -u)" -eq 0 ]]; then
    "$@"
    return
  fi

  if command -v sudo >/dev/null 2>&1; then
    sudo "$@"
    return
  fi

  fail "Need root or sudo for command: $*"
}

wait_for_backend_ready() {
  local endpoint="http://127.0.0.1:8000/api/v1/health/ready"
  local max_retries=60
  local retry=1

  while ((retry <= max_retries)); do
    if curl -fsS "${endpoint}" >/dev/null 2>&1; then
      log "Backend ready: ${endpoint}"
      return 0
    fi

    sleep 2
    retry=$((retry + 1))
  done

  warn "Backend health check failed after ${max_retries} retries."
  (
    cd "${BACKEND_DIR}"
    docker compose -f docker-compose.prod.yml logs --tail=80 migrate api worker beat || true
  )
  fail "Backend did not become ready."
}

write_nginx_conf() {
  run_as_root mkdir -p "$(dirname "${NGINX_SITE_CONF}")"

  run_as_root tee "${NGINX_SITE_CONF}" >/dev/null <<EOF
server {
    listen 80;
    server_name ${SERVER_NAME};

    root ${FRONTEND_WEB_ROOT};
    index index.html;

    location / {
        try_files \$uri \$uri/ /index.html;
    }

    location ~* ^/api/v1/conversations/.*/events$ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 3600;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF
}

deploy_backend() {
  if [[ ! -f "${BACKEND_ENV_FILE}" ]]; then
    [[ -f "${BACKEND_ENV_EXAMPLE}" ]] || fail "Missing ${BACKEND_ENV_EXAMPLE}"
    cp "${BACKEND_ENV_EXAMPLE}" "${BACKEND_ENV_FILE}"
    warn "Created ${BACKEND_ENV_FILE}. Please update production secrets before next deploy."
  fi

  ensure_auth_secret

  if grep -Eq '^DEEPSEEK_API_KEY=[[:space:]]*$' "${BACKEND_ENV_FILE}"; then
    warn "DEEPSEEK_API_KEY is empty. Auto-reply with DeepSeek will fail."
  fi

  log "Deploying backend containers..."
  (
    cd "${BACKEND_DIR}"
    docker compose -f docker-compose.prod.yml up -d --build
    docker compose -f docker-compose.prod.yml ps
  )

  wait_for_backend_ready
}

build_frontend() {
  log "Writing ${FRONTEND_ENV_PROD_LOCAL_FILE}..."
  cat >"${FRONTEND_ENV_PROD_LOCAL_FILE}" <<EOF
VITE_API_BASE_URL=${VITE_API_BASE_URL}
EOF

  log "Installing frontend deps and building..."
  (
    cd "${FRONTEND_DIR}"
    pnpm install --frozen-lockfile
    pnpm build
  )
}

publish_frontend() {
  [[ "${FRONTEND_WEB_ROOT}" != "/" ]] || fail "FRONTEND_WEB_ROOT cannot be /"
  run_as_root mkdir -p "${FRONTEND_WEB_ROOT}"

  if command -v rsync >/dev/null 2>&1; then
    run_as_root rsync -a --delete "${FRONTEND_DIR}/dist/" "${FRONTEND_WEB_ROOT}/"
  else
    run_as_root find "${FRONTEND_WEB_ROOT}" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
    run_as_root cp -a "${FRONTEND_DIR}/dist/." "${FRONTEND_WEB_ROOT}/"
  fi
}

reload_nginx() {
  if [[ "${SKIP_NGINX}" == "1" ]]; then
    warn "SKIP_NGINX=1, skipping nginx setup."
    return
  fi

  need_cmd nginx
  write_nginx_conf
  run_as_root nginx -t

  if command -v systemctl >/dev/null 2>&1; then
    run_as_root systemctl enable nginx >/dev/null 2>&1 || true
    run_as_root systemctl restart nginx
  else
    run_as_root nginx -s reload || run_as_root nginx
  fi
}

main() {
  [[ -d "${BACKEND_DIR}" ]] || fail "Missing backend dir: ${BACKEND_DIR}"
  [[ -d "${FRONTEND_DIR}" ]] || fail "Missing frontend dir: ${FRONTEND_DIR}"

  need_cmd docker
  docker compose version >/dev/null 2>&1 || fail "docker compose is unavailable"
  need_cmd curl
  need_cmd node
  need_cmd pnpm

  log "Config summary:"
  log "  PUBLIC_HOST=${PUBLIC_HOST}"
  log "  SERVER_NAME=${SERVER_NAME}"
  log "  VITE_API_BASE_URL=${VITE_API_BASE_URL}"
  log "  FRONTEND_WEB_ROOT=${FRONTEND_WEB_ROOT}"
  log "  NGINX_SITE_CONF=${NGINX_SITE_CONF}"
  log "  SKIP_NGINX=${SKIP_NGINX}"

  deploy_backend
  build_frontend
  publish_frontend
  reload_nginx

  log "Deployment completed."
  log "API health:  http://127.0.0.1:8000/api/v1/health/ready"
  log "Backend logs: cd backend && docker compose -f docker-compose.prod.yml logs -f"
  if [[ "${SKIP_NGINX}" != "1" ]]; then
    log "Web entry:   ${SITE_SCHEME}://${PUBLIC_HOST}"
  else
    log "Frontend dist published to ${FRONTEND_WEB_ROOT}"
  fi
}

main "$@"
