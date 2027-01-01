# The original osTicket on a server that an administrator reaches over SSH. Tests and demo only.
ARG BASE
FROM ${BASE} AS apache
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends openssh-server >/dev/null \
    && mkdir -p /run/sshd /root/.ssh && chmod 700 /root/.ssh

# The same osTicket behind Nginx and PHP-FPM, both from Debian. The image of PHP forbids Debian's PHP by a file.
FROM apache AS nginx
RUN rm -f /etc/apt/preferences.d/no-debian-php && apt-get update -qq \
    && apt-get install -y -qq --no-install-recommends nginx php-fpm php-mysql php-mbstring >/dev/null
COPY nginx.conf /etc/nginx/sites-enabled/default
COPY serve-nginx.sh /usr/local/bin/serve-nginx
RUN chmod 755 /usr/local/bin/serve-nginx
