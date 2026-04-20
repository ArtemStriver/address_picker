#!/bin/bash
set -e

DUMP_CUSTOM=/dumps/addresses.dump
DUMP_SQL=/dumps/addresses.sql

if [ -f "$DUMP_CUSTOM" ]; then
    echo "Загрузка данных из дампа (custom format)"
    pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --data-only "$DUMP_CUSTOM"
    echo "Готово"
elif [ -f "$DUMP_SQL" ]; then
    echo "Загрузка данных из дампа (plain SQL)"
    psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f "$DUMP_SQL"
    echo "Готово"
else
    echo "Дамп не найден (dumps/addresses.dump или dumps/addresses.sql). База пуста."
fi
