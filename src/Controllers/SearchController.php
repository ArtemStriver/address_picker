<?php

/**
 * Обрабатывает GET /api/search?q=... — возвращает список адресов по поисковому запросу.
 */
class SearchController
{
    public function handle(): void
    {
        $query = trim($_GET['q'] ?? '');

        if (mb_strlen($query) < 2) {
            Response::json(['results' => []]);
        }

        if (mb_strlen($query) > 100) {
            Response::error('Query too long');
        }

        if (!preg_match('/^[\p{L}\p{N}\s\-.,]+$/u', $query)) {
            Response::error('Invalid characters');
        }

        try {
            $pdo  = getConnection();
            $stmt = $pdo->prepare('SELECT * FROM search_addresses(:q::text, 10)');
            $stmt->execute([':q' => $query]);
            Response::json(['results' => $stmt->fetchAll()]);
        } catch (PDOException $e) {
            error_log($e->getMessage());
            Response::error('Database error', 500);
        }
    }
}
