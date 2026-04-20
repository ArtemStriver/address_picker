#!/bin/bash
# Применяет схему БД и восстанавливает дамп локально.
# Читает параметры подключения из .env.

set -e

if [ ! -f .env ]; then
    cp .env.example .env
    echo ".env создан из .env.example — отредактируй при необходимости"
fi

export $(grep -v '^#' .env | xargs)

export PGPASSWORD="${DB_PASS:-}"
HOST="${DB_HOST:-localhost}"
PORT="${DB_PORT:-5432}"
USER="${DB_USER:-postgres}"
DB="${DB_NAME:-fias_db}"

echo "Создаём базу данных если не существует..."
psql -h "$HOST" -p "$PORT" -U "$USER" -d postgres \
    -c "SELECT 1 FROM pg_database WHERE datname = '$DB'" | grep -q 1 \
    || psql -h "$HOST" -p "$PORT" -U "$USER" -d postgres -c "CREATE DATABASE \"$DB\""

echo "Применяем схему..."
psql -h "$HOST" -p "$PORT" -U "$USER" -d "$DB" -f sql/schema.sql

echo "Создаём функцию поиска..."
psql -h "$HOST" -p "$PORT" -U "$USER" -d "$DB" -f sql/search_fn.sql

DUMP=dumps/addresses.dump
if [ -f "$DUMP" ]; then
    echo "Восстанавливаем дамп..."
    pg_restore -h "$HOST" -p "$PORT" -U "$USER" -d "$DB" --no-owner --data-only "$DUMP"
    echo "Готово — база готова к работе."
else
    echo "Дамп не найден ($DUMP) — база пуста."
fi
