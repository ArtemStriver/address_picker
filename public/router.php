<?php

/**
 * Роутер для встроенного PHP-сервера (php -S).
 * Перенаправляет запросы /api/* в Front Controller, остальное отдает статикой.
 */

if (preg_match('/^\/api\//', $_SERVER['REQUEST_URI'])) {
    require __DIR__ . '/api/index.php';
    return true;
}

return false;
