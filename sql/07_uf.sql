-- Pergunta: a taxa de solução muda de estado para estado?
-- Todas as UFs do consumidor, da maior para a menor taxa entre avaliadas.
-- Reclamações por 100 mil habitantes não entram: a base não traz população.
SELECT
    uf,
    COUNT(*)                                             AS reclamacoes,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)   AS participacao_pct,
    ROUND(100.0 * SUM(avaliacao = 'Resolvida')
          / SUM(avaliacao IN ('Resolvida', 'Não Resolvida')), 1)         AS pct_resolvida_entre_avaliadas,
    ROUND(AVG(nota), 2)                                  AS nota_media,
    ROUND(AVG(tempo_resposta), 1)                        AS tempo_medio_dias
FROM reclamacoes
WHERE uf <> ''
GROUP BY uf
ORDER BY pct_resolvida_entre_avaliadas DESC;
