-- Pergunta: quais problemas os consumidores mais relatam?
-- 10 problemas mais citados, com o grupo a que pertencem e a taxa de
-- solução entre as reclamações avaliadas.
SELECT
    problema,
    grupo_problema,
    COUNT(*)                                             AS reclamacoes,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM reclamacoes), 1) AS participacao_pct,
    ROUND(100.0 * SUM(avaliacao = 'Resolvida')
          / SUM(avaliacao IN ('Resolvida', 'Não Resolvida')), 1)         AS pct_resolvida_entre_avaliadas,
    ROUND(AVG(nota), 2)                                  AS nota_media
FROM reclamacoes
GROUP BY problema, grupo_problema
ORDER BY reclamacoes DESC
LIMIT 10;
