# Reclamações de consumidores: quem resolve e em quanto tempo

Pelo índice oficial do Consumidor.gov.br, recalculado aqui, 80,9% das reclamações foram resolvidas. Entre os consumidores que avaliaram o atendimento, só 37,7% marcaram o problema como resolvido. Este estudo de caso explica de onde vem essa diferença, em 4.278.888 reclamações finalizadas de dez/25 a nov/26, e o que ela muda na hora de comparar setores e empresas.

[Painel para comparar um segmento com a média geral](https://carvalhoo3.github.io/reclamacoes-consumidor/painel.html)

![Resolvidas entre as avaliadas por segmento](graficos/solucao_por_segmento.png)

## O problema

Um gestor de atendimento quer saber se o setor dele resolve as reclamações melhor ou pior que os outros, e em quanto tempo responde. O Consumidor.gov.br publica os dados de todas as reclamações finalizadas, mas a régua oficial de solução conta como resolvida toda reclamação que o consumidor não avaliou. Como a maioria não avalia, esse índice fica acima de 60% em todos os segmentos com 10 mil reclamações ou mais.

Para responder bem, eu precisava de uma segunda régua e de um jeito de ler 12 meses de arquivos grandes, que mudaram de formato no meio do caminho. As perguntas foram:

1. Quantas reclamações cada segmento de mercado recebe.
2. Quanto cada segmento resolve e qual nota de satisfação recebe.
3. Quanto tempo as empresas levam para responder.
4. Como se saem as empresas com mais reclamações dentro dos 3 maiores segmentos.
5. Quais problemas aparecem mais.
6. Se o resultado muda por faixa etária, estado ou mês.

## Os dados

A fonte é o [Consumidor.gov.br, Dados Abertos](https://www.consumidor.gov.br/pages/dadosabertos/externo/), da Secretaria Nacional do Consumidor (Senacon, Ministério da Justiça). O mesmo conjunto está no [dados.gov.br](https://dados.gov.br/dados/conjuntos-dados/reclamacoes-do-consumidor-gov-br1), com licença Creative Commons Attribution (CC BY): uso livre com crédito à fonte.

Usei os 12 arquivos mensais de reclamações finalizadas de dez/2025 a nov/2026, os últimos 12 meses completos publicados. Do arquivo, guardei UF, faixa etária, data de finalização, tempo de resposta, empresa, segmento, grupo de problema, problema, se foi respondida, avaliação e nota. A base bruta passa de 130 MB em zip e fica fora do repositório; aqui vão só os resultados agregados.

As regras do índice de solução e das colunas de nota e tempo vêm do "Dicionário de Dados - Atualizado", versão 2 (09/09/2016), o único publicado no Consumidor.gov.br em dez/2026. Os arquivos até set/2026 seguem os nomes de colunas dele. O formato novo, de out/2026 em diante, não tem dicionário próprio; liguei as colunas novas às antigas pelo nome e pelo conteúdo.

## A abordagem

O `analise.py` lê cada arquivo mensal em blocos de 200 mil linhas, só com as colunas usadas, e grava num banco SQLite. Antes das contas, mostra mês a mês as linhas fora do mês, respondidas sem tempo, avaliadas sem nota, avaliações com valor estranho e tempos negativos.

A partir de out/2026 o formato mudou: cabeçalho em minúsculas e sem acento, data em dia/mês/ano, "Sim/Não" no lugar de "S/N" e alguns nomes escritos de outro jeito. O script padroniza tudo antes de gravar. Também juntei empresas que mudaram de nome quando a própria base cita o nome antigo (por exemplo, "meutudo (Antiga Parati Financeira)"), e "Cartões Itaú (atual Banco Itaú Unibanco)" foi para "Banco Itaú Unibanco".

Daí em diante, as respostas saem de 10 consultas comentadas em [`sql/`](sql/):

| Consulta | O que calcula |
|---|---|
| `00_visao_geral.sql` | totais, respondidas, avaliadas, as duas réguas de solução, nota e tempo |
| `01_volume_por_segmento.sql` | reclamações e empresas por segmento |
| `02_indicadores_por_segmento.sql` | solução, nota e tempo (média e mediana) por segmento |
| `03_tempo_resposta.sql` | respostas por dia, de 0 a 11 ou mais |
| `04_empresas_top3_setores.sql` | as 10 empresas com mais reclamações nos 3 maiores segmentos |
| `05_problemas.sql` | os 10 problemas mais citados |
| `06_faixa_etaria.sql` e `07_uf.sql` | resultado por idade e por estado |
| `08_mensal.sql` | volume e solução mês a mês |
| `09_empresas_por_segmento.sql` | empresas com 300 reclamações ou mais, para o painel |

O SQLite não tem função de mediana, então a consulta 02 numera as respostas de cada segmento por tempo com uma função de janela e tira a média das linhas do meio:

```sql
ordenado AS (
    SELECT
        segmento,
        tempo_resposta,
        ROW_NUMBER() OVER (PARTITION BY segmento ORDER BY tempo_resposta) AS posicao,
        COUNT(*)     OVER (PARTITION BY segmento)                         AS n
    FROM reclamacoes
    WHERE tempo_resposta IS NOT NULL
),
mediana AS (
    SELECT segmento, AVG(tempo_resposta) AS tempo_mediano
    FROM ordenado
    WHERE posicao IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY segmento
)
```

Escolhi como régua principal a taxa entre as avaliadas: das reclamações que o consumidor avaliou, quantas ele marcou como resolvidas. O índice oficial recalculado aparece ao lado em todas as tabelas. Para a taxa não depender de poucos casos, os segmentos entram nas tabelas a partir de 1.000 reclamações, a comparação entre segmentos usa os de 10 mil ou mais, o ranking de empresas pede 1.000 reclamações e 100 avaliações, e o comparador do painel mostra empresas com 300 reclamações ou mais.

O painel é montado pelo script a partir do `painel_modelo.html`, com os gráficos desenhados no navegador e sem biblioteca externa. Dá para trocar a medida (resolvidas, nota, tempo, volume), ver idade, estado ou mês e escolher um segmento para comparar com a média, com busca e ordenação das empresas. Sem JavaScript, a página mostra as imagens e os números.

## O resultado

<!-- CONCLUSOES:INICIO -->
1. Volume: foram 4.278.888 reclamações finalizadas de dez/25 a nov/26, envolvendo 1.875 empresas. O segmento Bancos, Financeiras e Administradoras de Cartão sozinho tem 41,8% delas, e os 3 maiores segmentos somam 55,4%. O volume mensal passou de 275 mil em dez/25 para 383 mil em nov/26, com pico de 432 mil em jul/26.
2. Solução: pelo índice no método oficial, recalculado aqui (quem não avalia conta como resolvida), 80,9% foram resolvidas. Só 30,6% dos consumidores avaliaram, e entre eles 37,7% disseram que o problema foi resolvido. A nota média foi 2,40 (de 1 a 5) e 55,7% das notas foram 1.
3. Diferença entre segmentos (com 10 mil reclamações ou mais): Operadoras de Telecomunicações (Telefonia, Internet, TV por assinatura) tem a maior taxa de resolvidas entre as avaliadas, 68,8% (nota 3,39); Provedores de Conteúdo e Outros Serviços na Internet tem a menor, 10,0% (nota 1,59).
4. Tempo: as empresas responderam 95,3% das reclamações, em média em 6,2 dias, e 40,3% das respostas saíram em até 5 dias. Por segmento, a média vai de 3,2 dias (Bancos de Dados e Cadastros de Consumidores) a 8,4 dias (Comércio Eletrônico e Farmácias).
5. Dentro de Bancos, Financeiras e Administradoras de Cartão, entre as 10 empresas com mais reclamações no período, a parte de reclamações marcadas como resolvidas por quem avaliou vai de 16,8% (Banco Santander) a 35,9% (Caixa Econômica Federal). Avaliar é opcional e quem avalia pode não representar todos os clientes; o número descreve esta base e não mede a qualidade geral do atendimento de cada empresa.
6. Problema mais citado: "Cálculo de juros, saldo devedor (contestação, solicitação de histórico, dúvidas)", com 8,7% das reclamações e 16,1% de resolvidas entre as avaliadas. Por idade, a menor taxa é a da faixa até 20 anos (29,6%); as outras faixas ficam entre 36,4% e 39,2%. Por UF, a taxa vai de 34,0% (TO) a 41,0% (DF e ES).
<!-- CONCLUSOES:FIM -->

Nos dois segmentos dos extremos, a régua oficial dá 68,1% e 87,8%; a régua de quem avaliou dá 10,0% e 68,8% ([`resultados/02_indicadores_por_segmento.csv`](resultados/02_indicadores_por_segmento.csv)). A segunda separa muito mais os setores, e é ela que mostra a um gestor de atendimento onde o setor dele está. A lista acima sai do `analise.py`, que grava o mesmo texto em `resultados/conclusoes.md` e os números em `resultados/numeros.json`.

## O que fica de fora

- Avaliar é opcional, e quem avalia pode ser diferente de quem não avalia. A taxa entre avaliadas descreve 30,6% das reclamações, e não todos os consumidores.
- No recálculo do índice oficial, reclamações sem resposta da empresa entram como não avaliadas. Por isso o número pode diferir do que a plataforma mostra na página de cada empresa, e o painel mostra a parte respondida ao lado.
- A nota (1 a 5) só existe quando o consumidor avalia, e o tempo de resposta só quando a empresa responde.
- Dois tempos de resposta negativos (jun/2026) viraram vazio. Cinco linhas têm nota sem a marcação de resolvida ou não resolvida e ficam fora das taxas.
- O formato de out/2026 em diante foi ligado ao antigo sem dicionário oficial. Se a Senacon publicar um, vale conferir a correspondência das colunas.

## Para refazer

Precisa de Python 3.9 ou mais novo, com pandas e matplotlib (`python -m pip install pandas matplotlib`), e do [7-Zip](https://www.7-zip.org/) para dois meses. Baixe os 12 arquivos para `dados/` (PowerShell, dentro da pasta do projeto). O site às vezes responde com erro 504, e o `--retry` tenta de novo:

```powershell
mkdir dados
$meses = @{
  "2025-12" = "20260100000010477"; "2026-01" = "20260200000010542"; "2026-02" = "20260300000010593"
  "2026-03" = "20260400000010666"; "2026-04" = "20260500000010723"; "2026-05" = "20260600000010792"
  "2026-06" = "20260700000010849"; "2026-07" = "20260800000010911"; "2026-08" = "20260900000010980"
  "2026-09" = "20261000000011035"; "2026-10" = "20261100000011098"; "2026-11" = "20261200000011153"
}
foreach ($m in $meses.Keys) {
  curl.exe -L --retry 5 -o "dados\finalizadas_$m.zip" "https://www.consumidor.gov.br/pages/publicacao/externo/$($meses[$m])/download"
}
```

O zip de maio/2026 traz um .7z dentro, e o de junho/2026 usa uma compressão que o Python não abre. Extraia os dois com o 7-Zip:

```powershell
$7z = "C:\Program Files\7-Zip\7z.exe"
& $7z e dados\finalizadas_2026-05.zip -odados\tmp -y
& $7z e (Get-ChildItem dados\tmp\*.7z).FullName -odados\tmp -y
Move-Item (Get-ChildItem dados\tmp\*.csv).FullName dados\finalizadas_2026-05.csv
Remove-Item dados\tmp -Recurse
& $7z e dados\finalizadas_2026-06.zip -odados\tmp -y
Move-Item (Get-ChildItem dados\tmp\*.csv).FullName dados\finalizadas_2026-06.csv
Remove-Item dados\tmp -Recurse
```

Depois rode `python -I analise.py` (leva uns 4 minutos). Ele gera `graficos/`, `resultados/` e `painel.html`. Se o `-I` der "No module named pandas", rode sem ele ou use um ambiente virtual.

Ferramentas: SQL (SQLite), Python, pandas, matplotlib, HTML/CSS/JavaScript.
