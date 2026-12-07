-- Pergunta: em quantos dias as empresas respondem?
-- Distribuição das reclamações respondidas pelo número de dias até a resposta.
-- O prazo da plataforma é de até 10 dias; acima disso fica numa faixa só.
SELECT
    CASE WHEN tempo_resposta >= 11 THEN 11 ELSE tempo_resposta END     AS dias,
    CASE WHEN tempo_resposta >= 11 THEN '11 ou mais'
         ELSE CAST(tempo_resposta AS TEXT) END                         AS rotulo,
    COUNT(*)                                                           AS reclamacoes,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)                 AS pct,
    ROUND(100.0 * SUM(COUNT(*)) OVER (ORDER BY CASE WHEN tempo_resposta >= 11
          THEN 11 ELSE tempo_resposta END) / SUM(COUNT(*)) OVER (), 1) AS pct_acumulado
FROM reclamacoes
WHERE tempo_resposta IS NOT NULL
GROUP BY dias, rotulo
ORDER BY dias;
