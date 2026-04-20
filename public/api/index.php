<?php

/**
 * Front Controller — единая точка входа для всех API-запросов.
 * Подключает зависимости, регистрирует маршруты и запускает роутер.
 */

require_once __DIR__ . '/../../src/db.php';
require_once __DIR__ . '/../../src/Response.php';
require_once __DIR__ . '/../../src/Router.php';
require_once __DIR__ . '/../../src/Controllers/SearchController.php';
require_once __DIR__ . '/../../src/Controllers/SelectController.php';

$router = new Router();
$router->get('/api/search', [new SearchController(), 'handle']);
$router->post('/api/select', [new SelectController(), 'handle']);
$router->dispatch();
