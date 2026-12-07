-- Visão geral do período: quantas reclamações, quantas a empresa respondeu,
-- quantas o consumidor avaliou e como avaliou.
-- Regras (dicionário de dados do Consumidor.gov.br):
--   * Índice no método oficial (recalculado): reclamação que o consumidor não
--     avaliou conta como resolvida. Aqui isso inclui as que a empresa não
--     respondeu, então o número pode diferir do que a plataforma mostra.
--     Por isso também calculo a taxa só entre as avaliadas.
--   * Nota de satisfação (1 a 5): só existe quando o consumidor avaliou.
--   * Tempo de resposta (dias): só existe quando a empresa respondeu.
--   * Avaliada = marcada como "Resolvida" ou "Não Resolvida". Poucas linhas
--     vêm com nota mas sem essa marcação; elas ficam fora das taxas.
SELECT
    COUNT(*)                                                         AS reclamacoes,
    MIN(data_finalizacao)                                            AS primeira_data,
    MAX(data_finalizacao)                                            AS ultima_data,
    COUNT(DISTINCT empresa)                                          AS empresas,
    COUNT(DISTINCT segmento)                                         AS segmentos,
    ROUND(100.0 * AVG(respondida = 'S'), 1)                          AS pct_respondidas,
    ROUND(100.0 * AVG(avaliacao IN ('Resolvida', 'Não Resolvida')), 1)               AS pct_avaliadas,
    ROUND(100.0 * AVG(avaliacao IN ('Resolvida', 'Não Avaliada')), 1) AS indice_solucao_oficial,
    ROUND(100.0 * SUM(avaliacao = 'Resolvida')
          / SUM(avaliacao IN ('Resolvida', 'Não Resolvida')), 1)                     AS pct_resolvida_entre_avaliadas,
    -- as três partes que somam (quase) 100%: marcou resolvida, marcou não resolvida, não avaliou
    ROUND(100.0 * AVG(avaliacao = 'Resolvida'), 1)                   AS pct_marcou_resolvida,
    ROUND(100.0 * AVG(avaliacao = 'Não Resolvida'), 1)               AS pct_marcou_nao_resolvida,
    ROUND(100.0 * AVG(avaliacao = 'Não Avaliada'), 1)                AS pct_nao_avaliada,
    ROUND(AVG(nota), 2)                                              AS nota_media,
    ROUND(100.0 * AVG(CASE WHEN nota IS NOT NULL THEN nota = 1 END), 1) AS pct_nota_1,
    ROUND(AVG(tempo_resposta), 1)                                    AS tempo_medio_dias
FROM reclamacoes;
