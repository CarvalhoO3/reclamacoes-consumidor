-- Pergunta: quais segmentos de mercado recebem mais reclamações?
-- Segmento = principal segmento de mercado da empresa reclamada.
SELECT
    segmento,
    COUNT(*)                                            AS reclamacoes,
    COUNT(DISTINCT empresa)                             AS empresas,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)  AS participacao_pct
FROM reclamacoes
GROUP BY segmento
ORDER BY reclamacoes DESC;
