-- Поиск адресов по неточному совпадению с ранжированием по релевантности.
-- Использует trigram-индекс (pg_trgm) и word_similarity для сортировки.
DROP FUNCTION IF EXISTS search_addresses(text, integer);
DROP FUNCTION IF EXISTS search_addresses(text, integer, text);

CREATE FUNCTION search_addresses(
    query TEXT,
    lim   INT DEFAULT 10
)
RETURNS TABLE (
    id           BIGINT,
    full_address TEXT,
    region       TEXT,
    city         TEXT,
    street       TEXT,
    house        TEXT
)
LANGUAGE plpgsql AS $$
DECLARE
    search_pattern TEXT;
BEGIN
    search_pattern := '%' || replace(trim(query), ' ', '%') || '%';

    RETURN QUERY
    SELECT
        a.id,
        a.full_address,
        a.region,
        a.city,
        a.street,
        a.house
    FROM addresses a
    WHERE a.full_address ILIKE search_pattern
    ORDER BY
        CASE
            WHEN regexp_replace(a.city,   '^\S+\.\s*', '') ILIKE query || '%' THEN 0
            WHEN regexp_replace(a.region, '^\S+\.\s*', '') ILIKE query || '%' THEN 1
            WHEN a.city   ILIKE '%' || query || '%'                            THEN 2
            WHEN regexp_replace(a.street, '^\S+\.\s*', '') ILIKE query || '%' THEN 3
            ELSE 4
        END,
        CASE WHEN a.city ILIKE 'г.%' THEN 0 ELSE 1 END,
        word_similarity(query, a.full_address) DESC
    LIMIT lim;
END;
$$;
