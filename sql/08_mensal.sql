-- Pergunta: o volume e a solução mudaram ao longo dos 12 meses?
-- Mês = mês em que a reclamação foi finalizada.
SELECT
    mes,
    COUNT(*)                                             AS reclamacoes,
    ROUND(100.0 * SUM(avaliacao = 'Resolvida')
          / SUM(avaliacao IN ('Resolvida', 'Não Resolvida')), 1)         AS pct_resolvida_entre_avaliadas,
    ROUND(AVG(nota), 2)                                  AS nota_media,
    ROUND(AVG(tempo_resposta), 1)                        AS tempo_medio_dias
FROM reclamacoes
GROUP BY mes
ORDER BY mes;
