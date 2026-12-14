-- Pergunta: a régua oficial e a régua de quem avaliou ordenam os segmentos
-- do mesmo jeito?
-- Só segmentos com 10 mil reclamações ou mais.
--   regua_oficial   = (marcou resolvida + não avaliou) / total
--   regua_avaliadas = marcou resolvida / (marcou resolvida + marcou não resolvida)
--   piso            = marcou resolvida / total (se ninguém que ficou calado
--                     tivesse sido atendido)
-- O teto do mesmo raciocínio é a própria régua oficial: ela supõe que todo
-- consumidor que não avaliou saiu satisfeito.
-- As contagens saem junto para o analise.py calcular os intervalos.
WITH contagem AS (
    SELECT
        segmento,
        COUNT(*)                          AS reclamacoes,
        SUM(avaliacao = 'Resolvida')      AS marcou_resolvida,
        SUM(avaliacao = 'Não Resolvida')  AS marcou_nao_resolvida,
        SUM(avaliacao = 'Não Avaliada')   AS nao_avaliou
    FROM reclamacoes
    GROUP BY segmento
    HAVING COUNT(*) >= 10000
),
reguas AS (
    SELECT
        *,
        1.0 * (marcou_resolvida + nao_avaliou) / reclamacoes                AS regua_oficial,
        1.0 * marcou_resolvida / (marcou_resolvida + marcou_nao_resolvida)  AS regua_avaliadas,
        1.0 * marcou_resolvida / reclamacoes                                AS piso
    FROM contagem
)
SELECT
    segmento,
    reclamacoes,
    marcou_resolvida,
    marcou_nao_resolvida,
    nao_avaliou,
    ROUND(100 * piso, 1)                                AS piso_pct,
    ROUND(100 * regua_avaliadas, 1)                     AS regua_avaliadas_pct,
    ROUND(100 * regua_oficial, 1)                       AS regua_oficial_pct,
    RANK() OVER (ORDER BY regua_oficial DESC)           AS posicao_oficial,
    RANK() OVER (ORDER BY regua_avaliadas DESC)         AS posicao_avaliadas,
    -- positivo: o segmento sobe quando a régua passa a ser a de quem avaliou
    RANK() OVER (ORDER BY regua_oficial DESC)
      - RANK() OVER (ORDER BY regua_avaliadas DESC)     AS posicoes_que_muda
FROM reguas
ORDER BY posicao_avaliadas;
