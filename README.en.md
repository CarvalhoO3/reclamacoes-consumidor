# Two yardsticks for the same complaint

*Leia em português: [README.md](README.md)*

**Can the official resolution index of Brazil's Consumidor.gov.br be used to compare industries?**

Among consumers who rated the outcome, **37.7%** said their problem was solved, with a 95% interval of **32.2% to 43.4%**. The official index, which I recomputed from the same data, reads 80.9%, because it counts every complaint the consumer left unrated as solved, and 69.4% were left unrated. That rule also reorders the industries: banks, lenders and card issuers, with 41.8% of all complaints, rank 8th of 28 segments on the official index and 22nd on the rated-only rate. Resampling companies, that rank stays between 19th and 25th.

The data covers 4,278,888 closed complaints from Dec 2025 to Nov 2026, filed against 1,875 companies.

[Open the dashboard](https://carvalhoo3.github.io/reclamacoes-consumidor/painel.html) (in Portuguese) to pick a segment and see its companies.

![For each segment, the rated-only rate with its 95% interval and the official index](graficos/duas_reguas.png)

## The situation

A customer service manager wants to know whether their industry solves complaints better or worse than others. Consumidor.gov.br, run by Brazil's National Consumer Secretariat (Senacon), publishes every closed complaint with a label set by the consumer: solved, not solved or not rated. The official index adds solved and not rated. Since most people never rate, the index stays high (no large segment falls below 62.8%) and barely tells one industry from another.

I kept both yardsticks side by side:

- official, recomputed: (solved + not rated) / all complaints;
- rated only: solved / (solved + not solved).

Together they also bound the truth. If every silent consumer had been satisfied, the real figure would be the official 80.9%. If none had, it would be the 11.5% who marked their complaint as solved. The rated-only rate sits between the two and is the only one that comes from an answer the consumer gave.

## The query behind the ranking change

[`sql/10_duas_reguas_por_segmento.sql`](sql/10_duas_reguas_por_segmento.sql) runs inside `analise.py` with the other queries. The `contagem` CTE collapses 4.28 million rows into one per segment, `reguas` computes the three rates, and the `RANK()` window functions give each segment's position under both yardsticks and the gap between them.

```sql
WITH contagem AS (
    SELECT segmento,
           COUNT(*)                          AS reclamacoes,
           SUM(avaliacao = 'Resolvida')      AS marcou_resolvida,
           SUM(avaliacao = 'Não Resolvida')  AS marcou_nao_resolvida,
           SUM(avaliacao = 'Não Avaliada')   AS nao_avaliou
    FROM reclamacoes
    GROUP BY segmento
    HAVING COUNT(*) >= 10000
),
reguas AS (
    SELECT *,
           1.0 * (marcou_resolvida + nao_avaliou) / reclamacoes                AS regua_oficial,
           1.0 * marcou_resolvida / (marcou_resolvida + marcou_nao_resolvida)  AS regua_avaliadas,
           1.0 * marcou_resolvida / reclamacoes                                AS piso
    FROM contagem
)
SELECT segmento,
       ROUND(100 * regua_avaliadas, 1)                AS regua_avaliadas_pct,
       ROUND(100 * regua_oficial, 1)                  AS regua_oficial_pct,
       RANK() OVER (ORDER BY regua_oficial DESC)      AS posicao_oficial,
       RANK() OVER (ORDER BY regua_avaliadas DESC)    AS posicao_avaliadas,
       RANK() OVER (ORDER BY regua_oficial DESC)
         - RANK() OVER (ORDER BY regua_avaliadas DESC) AS posicoes_que_muda
FROM reguas
ORDER BY posicao_avaliadas;
```

(The full file also returns the raw counts and the floor.) Three segments drop 10 places or more when the yardstick changes: banks and lenders, credit bureaus, and debt collection agencies. The largest climb is road transport, from 21st to 12th.

Queries `00` to `09` answer the supporting questions (volume, response time, companies in the 3 largest segments, top problems, age, state, month, and the data behind the dashboard's comparison tool). Query `11` returns per-company counts for the bootstrap. SQLite has no median function, so query `02` numbers each segment's response times with `ROW_NUMBER() OVER (PARTITION BY segmento ORDER BY tempo_resposta)` and averages the middle rows.

## How much I trust the numbers

A Wilson interval for the overall rate runs from 37.61% to 37.78%. It assumes each complaint is an independent draw, which does not hold here: complaints against the same company, handled by the same team under the same policy, tend to end the same way. So I resample companies instead, 4,000 times over 1,881 company and segment pairs, and the 95% interval widens to 32.2% to 43.4%.

The same bootstrap, run inside each segment, gives every row of the chart its interval and a range for its rank ([`resultados/12_intervalos_por_segmento.csv`](resultados/12_intervalos_por_segmento.csv)). For banks and lenders, the rated-only rate falls between 23.6% and 29.8%; the rank falls between 6th and 12th on the official index and between 19th and 25th on the rated-only rate. The two rank ranges do not overlap.

Across the 28 segments with at least 10,000 complaints, the Spearman correlation between the two yardsticks is 0.69 (p < 0.001, permutation test with 20,000 shuffles). They agree on direction, with enough slack to swap large industries around.

Every segment uses the same 12 months and the same definition of a rated complaint, and only segments with at least 10,000 complaints enter the comparison. Company rankings require 1,000 complaints and 100 ratings.

## Other findings

Companies answered 95.3% of complaints, in 6.2 days on average. Among large segments, telecom operators have the highest rated-only rate (68.8%) and online content providers the lowest (10.0%). The most frequent problem, disputes over interest and outstanding balance, accounts for 8.7% of complaints, with 16.1% solved among those rated. The full list, in Portuguese, is in [`resultados/conclusoes.md`](resultados/conclusoes.md).

## Where this data can mislead

- Rating is optional. Among the 354 companies with at least 1,000 complaints, the share of customers who rate and the solved rate move together (Spearman 0.32, p < 0.001). Silent consumers may have had a different outcome, and the bootstrap does not cover that bias; it only measures variation between companies.
- In the recomputed official index, complaints the company never answered count as not rated, so it can differ from what the platform shows on each company's page.
- The segment is the company's main segment, which may differ from the topic of the complaint.
- Months follow the date the complaint was closed.
- Ratings exist only when the consumer rates, and response time only when the company answers. A handful of negative response times were set to missing.
- From Oct 2026 the files changed format and came without a data dictionary. I matched the new columns to the old ones by name and content.
- This describes the data. It does not explain why one industry solves more than another, nor does it grade any company's overall service.

## Decisions along the way

I made the rated-only rate the headline because it is the only one that reflects an actual answer from the consumer, and I kept the official index next to it everywhere so a reader can disagree with me holding both numbers.

My first interval was Wilson's. It came out under a tenth of a point each way, and that made me suspicious, so I switched to a bootstrap over companies. The interval got dozens of times wider, and that is the one at the top of this page.

The environment I used had no scipy. Instead of adding a dependency, I wrote the bootstrap in numpy and got p-values from permutation tests, which need only shuffling and counting. The seed is fixed, so every run reproduces the same numbers.

Reading the files took more work than the analysis. In Oct 2026 the header switched to lowercase without accents, dates to day/month/year, and "S/N" to "Sim/Não". I also merged companies that were renamed when the data itself cites the old name.

One thing I could not automate: the May 2026 zip contains a .7z file, and the June 2026 zip uses a compression method Python's `zipfile` cannot read. Those two months still need 7-Zip by hand.

## With one more week

- Model who rates, using age band, state, response time and company, and reweight the rate instead of only showing floor and ceiling.
- Replace the company ranking with a funnel plot (rate against number of ratings) to show who is out of line for their size.
- Track segment ranks month by month to see whether the gap between yardsticks holds.
- Read the .7z with a library and drop the manual download step.

## Running it

Python 3.9+ with pandas, numpy and matplotlib, plus [7-Zip](https://www.7-zip.org/) for two months. The download script (PowerShell) is in the Portuguese [README](README.md#rodar-de-novo). Then `python -I analise.py` builds the SQLite database in `dados/`, runs the queries and writes `resultados/`, `graficos/` and `painel.html`. `python -I analise.py --usar-banco` reruns only the analysis on an existing database, and `python conferir_numeros.py` checks that every number in the texts appears in `resultados/`.

## Source and licenses

Data: [Consumidor.gov.br open data](https://www.consumidor.gov.br/pages/dadosabertos/externo/), published by Senacon (Ministry of Justice and Public Security). The Consumidor.gov.br page names no license; the same dataset on [dados.gov.br](https://dados.gov.br/dados/conjuntos-dados/reclamacoes-do-consumidor-gov-br1) states "Creative Commons Attribution" (CC BY), under Brazil's federal open data policy ([Decree 8,777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm)). The repository keeps only aggregated results; the monthly files stay in `dados/`, outside Git.

Code: [MIT license](LICENSE).

Tools: SQL (SQLite), Python (pandas, numpy, matplotlib), plain HTML, CSS and JavaScript.
