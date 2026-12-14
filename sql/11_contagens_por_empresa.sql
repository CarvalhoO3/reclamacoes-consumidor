-- Base dos intervalos de confiança: contagens de cada empresa em cada
-- segmento. O analise.py reamostra empresas (e não reclamações soltas),
-- porque reclamações da mesma empresa tendem a ter o mesmo desfecho.
SELECT
    segmento,
    empresa,
    COUNT(*)                          AS reclamacoes,
    SUM(avaliacao = 'Resolvida')      AS marcou_resolvida,
    SUM(avaliacao = 'Não Resolvida')  AS marcou_nao_resolvida,
    SUM(avaliacao = 'Não Avaliada')   AS nao_avaliou
FROM reclamacoes
GROUP BY segmento, empresa
ORDER BY segmento, reclamacoes DESC;
