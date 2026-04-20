#!/bin/sh
set -e

# Создает .env из примера если файл отсутствует
if [ ! -f /var/www/html/.env ]; then
    cp /var/www/html/.env.example /var/www/html/.env
    echo ".env создан из .env.example"
fi

exec apache2-foreground
