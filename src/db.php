<?php
/**
 * Возвращает singleton-соединение с базой данных ФИАС.
 *
 * Локально: export $(grep -v '^#' .env | xargs) && php -S localhost:8000 -t public/ public/router.php
 * Docker:   переменные передаются через docker-compose.yml
 *
 * Returns:
 *     PDO-объект с настроенным режимом ошибок и fetch-mode.
 *
 * Throws:
 *     PDOException: при невозможности подключиться к БД.
 */
function getConnection(): PDO {
    static $pdo = null;
    if ($pdo === null) {
        $dsn = sprintf(
            'pgsql:host=%s;port=%s;dbname=%s',
            getenv('DB_HOST') ?: 'localhost',
            getenv('DB_PORT') ?: '5432',
            getenv('DB_NAME') ?: 'fias_db'
        );
        $pdo = new PDO($dsn, getenv('DB_USER') ?: 'postgres', getenv('DB_PASS') ?: '', [
            PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
    }
    return $pdo;
}
