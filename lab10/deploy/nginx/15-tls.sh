#!/bin/sh
set -eu
cd "${TLS_DIR:-/etc/nginx/tls}"
case "$TLS_MODE" in
    provided)
        test -s fullchain.pem && test -s privkey.pem || {
            echo "TLS_MODE=provided requires fullchain.pem and privkey.pem" >&2
            exit 1
        }
        ;;
    demo)
        if [ "$SITE_HOST" != localhost ]; then
            echo "Demo TLS is available for localhost only. Supply your domain certificate with TLS_MODE=provided." >&2
            exit 1
        fi
        if [ ! -s privkey.pem ] || ! openssl x509 -in fullchain.pem -noout -checkend 86400 >/dev/null 2>&1; then
            umask 077
            openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 30 \
                -subj '/CN=localhost' \
                -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' \
                -addext 'basicConstraints=critical,CA:FALSE' \
                -addext 'extendedKeyUsage=serverAuth' \
                -keyout privkey.pem -out fullchain.pem
        fi
        ;;
    *) echo "Unknown TLS_MODE: $TLS_MODE" >&2; exit 1 ;;
esac
