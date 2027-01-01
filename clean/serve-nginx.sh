#!/bin/sh
# Starts PHP-FPM and Nginx after install.sh has prepared osTicket. Tests only.
set -eu
fpm=$(ls /usr/sbin/php-fpm8.* | head -n 1)
version=${fpm#/usr/sbin/php-fpm}
mkdir -p /run/php
sed -i 's|^listen = .*|listen = /run/php/fpm.sock|' "/etc/php/$version/fpm/pool.d/www.conf"
# The same settings as for Apache: errors go to the log, mail goes to Mailpit.
cp /usr/local/etc/php/conf.d/saf-stand.ini "/etc/php/$version/fpm/conf.d/99-saf-stand.ini"
"$fpm" --daemonize
exec nginx -g 'daemon off;'
