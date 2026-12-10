# syntax=docker/dockerfile:1

FROM node:22-alpine AS build

WORKDIR /app
ENV NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt

# Trust a corporate/self-signed CA when provided as a build secret
# (see docker-compose.override.yml). Ignored on machines without it.
RUN --mount=type=secret,id=ca_cert,required=false \
    if [ -s /run/secrets/ca_cert ]; then \
      cat /run/secrets/ca_cert >> /etc/ssl/certs/ca-certificates.crt; \
    fi

COPY services/web/package.json services/web/package-lock.json services/web/.npmrc ./
RUN npm ci --no-audit --no-fund || npm ci --no-audit --no-fund

COPY services/web/ ./
RUN npm run build

FROM nginxinc/nginx-unprivileged:1.27-alpine AS runtime

COPY services/web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/static /usr/share/nginx/html

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8080/ >/dev/null || exit 1

CMD ["nginx", "-g", "daemon off;"]
