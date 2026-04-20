<?php

/**
 * Минимальный роутер: регистрирует GET/POST маршруты и вызывает нужный обработчик.
 */
class Router
{
    private array $routes = [];

    public function get(string $path, callable $handler): void
    {
        $this->routes['GET'][$path] = $handler;
    }

    public function post(string $path, callable $handler): void
    {
        $this->routes['POST'][$path] = $handler;
    }

    public function dispatch(): void
    {
        $method  = $_SERVER['REQUEST_METHOD'];
        $path    = strtok($_SERVER['REQUEST_URI'], '?');
        $handler = $this->routes[$method][$path] ?? null;

        if (!$handler) {
            Response::error('Not found', 404);
        }

        $handler();
    }
}
