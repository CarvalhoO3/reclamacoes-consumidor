-- Base do painel: indicadores de cada empresa com pelo menos 300
-- reclamações no período, para o gestor comparar empresas do mesmo segmento.
SELECT
    segmento,
    empresa,
    COUNT(*)                                             AS reclamacoes,
    ROUND(100.0 * AVG(respondida = 'S'), 1)              AS pct_respondidas,
    SUM(avaliacao IN ('Resolvida', 'Não Resolvida'))                     AS avaliadas,
    ROUND(100.0 * AVG(avaliacao IN ('Resolvida', 'Não Avaliada')), 1) AS indice_solucao_oficial,
    ROUND(100.0 * SUM(avaliacao = 'Resolvida')
          / NULLIF(SUM(avaliacao IN ('Resolvida', 'Não Resolvida')), 0), 1) AS pct_resolvida_entre_avaliadas,
    ROUND(AVG(nota), 2)                                  AS nota_media,
    ROUND(AVG(tempo_resposta), 1)                        AS tempo_medio_dias
FROM reclamacoes
GROUP BY segmento, empresa
HAVING COUNT(*) >= 300
ORDER BY segmento, reclamacoes DESC;
