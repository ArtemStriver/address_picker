<?php

/**
 * Обрабатывает POST /api/select — подтверждает выбор адреса и возвращает полные данные по id.
 */
class SelectController
{
    public function handle(): void
    {
        $body = json_decode(file_get_contents('php://input'), true);
        $id   = $body['id'] ?? null;

        if (!isset($id) || !filter_var($id, FILTER_VALIDATE_INT) || (int)$id <= 0) {
            Response::error('Invalid id');
        }

        try {
            $pdo  = getConnection();
            $stmt = $pdo->prepare(
                'SELECT id, full_address, region, city, street, house FROM addresses WHERE id = :id'
            );
            $stmt->execute([':id' => (int)$id]);
            $row = $stmt->fetch();

            if (!$row) {
                Response::error('Address not found', 404);
            }

            Response::json(['address' => $row]);
        } catch (PDOException $e) {
            error_log($e->getMessage());
            Response::error('Database error', 500);
        }
    }
}
