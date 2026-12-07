-- Pergunta: dentro dos 3 segmentos com mais reclamações, quais empresas
-- recebem mais reclamações e qual a taxa de solução de cada uma?
-- Só empresas com pelo menos 1.000 reclamações e 100 avaliadas no período.
-- Mostro as 10 com mais reclamações em cada segmento. Só números da base.
WITH top3 AS (
    SELECT segmento
    FROM reclamacoes
    GROUP BY segmento
    ORDER BY COUNT(*) DESC
    LIMIT 3
),
por_empresa AS (
    SELECT
        r.segmento,
        r.empresa,
        COUNT(*)                                   AS reclamacoes,
        SUM(r.avaliacao IN ('Resolvida', 'Não Resolvida'))         AS avaliadas,
        SUM(r.avaliacao = 'Resolvida')             AS resolvidas,
        SUM(r.avaliacao IN ('Resolvida', 'Não Avaliada')) AS resolvidas_oficial,
        AVG(r.nota)                                AS nota_media,
        AVG(r.tempo_resposta)                      AS tempo_medio,
        AVG(r.respondida = 'S')                    AS respondidas
    FROM reclamacoes r
    JOIN top3 t ON t.segmento = r.segmento
    GROUP BY r.segmento, r.empresa
    HAVING COUNT(*) >= 1000 AND SUM(r.avaliacao IN ('Resolvida', 'Não Resolvida')) >= 100
),
ranqueado AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY segmento ORDER BY reclamacoes DESC) AS posicao
    FROM por_empresa
)
SELECT
    segmento,
    posicao,
    empresa,
    reclamacoes,
    ROUND(100.0 * respondidas, 1)                       AS pct_respondidas,
    ROUND(100.0 * resolvidas_oficial / reclamacoes, 1)  AS indice_solucao_oficial,
    ROUND(100.0 * resolvidas / avaliadas, 1)            AS pct_resolvida_entre_avaliadas,
    avaliadas,
    ROUND(nota_media, 2)                                AS nota_media,
    ROUND(tempo_medio, 1)                               AS tempo_medio_dias
FROM ranqueado
WHERE posicao <= 10
ORDER BY (SELECT COUNT(*) FROM reclamacoes x WHERE x.segmento = ranqueado.segmento) DESC,
         posicao;
