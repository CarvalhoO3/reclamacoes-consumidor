-- Pergunta: a experiência muda com a idade do consumidor?
-- Mesmos indicadores por faixa etária, na ordem das idades.
SELECT
    CASE faixa_etaria
        WHEN 'até 20 anos'        THEN 1
        WHEN 'entre 21 a 30 anos' THEN 2
        WHEN 'entre 31 a 40 anos' THEN 3
        WHEN 'entre 41 a 50 anos' THEN 4
        WHEN 'entre 51 a 60 anos' THEN 5
        WHEN 'entre 61 a 70 anos' THEN 6
        WHEN 'mais de 70 anos'    THEN 7
    END                                                  AS ordem,
    faixa_etaria,
    COUNT(*)                                             AS reclamacoes,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)   AS participacao_pct,
    ROUND(100.0 * AVG(avaliacao IN ('Resolvida', 'Não Resolvida')), 1)   AS pct_avaliadas,
    ROUND(100.0 * SUM(avaliacao = 'Resolvida')
          / SUM(avaliacao IN ('Resolvida', 'Não Resolvida')), 1)         AS pct_resolvida_entre_avaliadas,
    ROUND(AVG(nota), 2)                                  AS nota_media
FROM reclamacoes
WHERE faixa_etaria <> ''
GROUP BY faixa_etaria
ORDER BY ordem;
