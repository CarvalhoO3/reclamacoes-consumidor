-- Pergunta: quais segmentos resolvem melhor e respondem mais rápido?
-- Só segmentos com pelo menos 1.000 reclamações no período, para a
-- taxa não depender de poucos casos.
-- Indicadores:
--   indice_solucao_oficial = índice no método oficial (recalculado):
--     (resolvidas + não avaliadas) / total, com as não respondidas no total
--   pct_resolvida_entre_avaliadas = resolvidas / (resolvidas + não resolvidas)
--   nota_media = média das notas de 1 a 5 (só quem avaliou)
--   tempo_medio_dias e tempo_mediano_dias = só reclamações respondidas
-- SQLite não tem MEDIAN(): numero as linhas de cada segmento por tempo
-- e tiro a média das linhas do meio.
WITH base AS (
    SELECT
        segmento,
        COUNT(*)                                     AS reclamacoes,
        SUM(respondida = 'S')                        AS respondidas,
        SUM(avaliacao IN ('Resolvida', 'Não Resolvida'))             AS avaliadas,
        SUM(avaliacao = 'Resolvida')                 AS resolvidas,
        SUM(avaliacao IN ('Resolvida', 'Não Avaliada')) AS resolvidas_oficial,
        AVG(nota)                                    AS nota_media,
        AVG(tempo_resposta)                          AS tempo_medio
    FROM reclamacoes
    GROUP BY segmento
    HAVING COUNT(*) >= 1000
),
ordenado AS (
    SELECT
        segmento,
        tempo_resposta,
        ROW_NUMBER() OVER (PARTITION BY segmento ORDER BY tempo_resposta) AS posicao,
        COUNT(*)     OVER (PARTITION BY segmento)                         AS n
    FROM reclamacoes
    WHERE tempo_resposta IS NOT NULL
),
mediana AS (
    SELECT segmento, AVG(tempo_resposta) AS tempo_mediano
    FROM ordenado
    WHERE posicao IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY segmento
)
SELECT
    b.segmento,
    b.reclamacoes,
    ROUND(100.0 * b.respondidas / b.reclamacoes, 1)          AS pct_respondidas,
    ROUND(100.0 * b.avaliadas / b.reclamacoes, 1)            AS pct_avaliadas,
    ROUND(100.0 * b.resolvidas_oficial / b.reclamacoes, 1)   AS indice_solucao_oficial,
    ROUND(100.0 * b.resolvidas / b.avaliadas, 1)             AS pct_resolvida_entre_avaliadas,
    ROUND(b.nota_media, 2)                                   AS nota_media,
    ROUND(b.tempo_medio, 1)                                  AS tempo_medio_dias,
    m.tempo_mediano                                          AS tempo_mediano_dias
FROM base b
LEFT JOIN mediana m ON m.segmento = b.segmento
ORDER BY b.reclamacoes DESC;
