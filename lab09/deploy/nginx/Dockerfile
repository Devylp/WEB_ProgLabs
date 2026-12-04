FROM nginx:stable
RUN openssl version
COPY default.conf.template /etc/nginx/templates/default.conf.template
COPY 15-tls.sh /docker-entrypoint.d/15-tls.sh
RUN chmod 755 /docker-entrypoint.d/15-tls.sh
