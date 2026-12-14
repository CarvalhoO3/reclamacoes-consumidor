# Duas réguas para a mesma reclamação

*Read in English: [README.en.md](README.en.md)*

**O índice oficial de solução do Consumidor.gov.br serve para comparar setores?**

Entre os consumidores que avaliaram o atendimento, **37,7%** tiveram o problema resolvido, com intervalo de 95% de **32,2% a 43,4%**. O índice no método oficial, que recalculei com a mesma base, dá 80,9%, porque conta como resolvida toda reclamação que o consumidor deixou sem avaliação, e 69,4% ficaram assim. A regra também mexe na ordem dos setores: bancos, financeiras e administradoras de cartão, que somam 41,8% das reclamações, estão em 8º lugar entre 28 segmentos pela régua oficial e em 22º pela régua de quem avaliou. Reamostrando as empresas, essa posição fica entre 19º e 25º.

A base tem 4.278.888 reclamações finalizadas de dez/25 a nov/26, contra 1.875 empresas.

[Abrir o painel](https://carvalhoo3.github.io/reclamacoes-consumidor/painel.html), onde dá para escolher um segmento e ver as empresas dele.

![Para cada segmento, a taxa entre quem avaliou com intervalo de 95% e o índice no método oficial](graficos/duas_reguas.png)

## O pedido

Um gestor de atendimento quer saber se o setor dele resolve reclamações melhor ou pior que os outros. O Consumidor.gov.br publica todas as reclamações finalizadas, com uma marcação feita pelo consumidor: resolvida, não resolvida ou não avaliada. O índice oficial de solução soma as resolvidas e as não avaliadas. Como a maioria não avalia, o índice fica perto do teto: nenhum segmento grande tem menos de 62,8%, e ele quase não separa um setor do outro.

Usei duas réguas lado a lado em vez de escolher uma no escuro:

- a régua oficial, recalculada aqui: (resolvidas + não avaliadas) / total;
- a régua de quem avaliou: resolvidas / (resolvidas + não resolvidas).

Elas também dão os limites do que é possível. Se todo consumidor calado tivesse saído atendido, o número real seria a régua oficial, 80,9%. Se nenhum tivesse, seria só a parte que marcou resolvida, 11,5%. A régua de quem avaliou fica no meio e é a única que vem de uma resposta do consumidor.

## A consulta que troca a régua

Está em [`sql/10_duas_reguas_por_segmento.sql`](sql/10_duas_reguas_por_segmento.sql) e roda dentro do `analise.py`, como as outras. A CTE `contagem` agrega 4,28 milhões de linhas em uma por segmento; `reguas` calcula as três taxas; as funções de janela `RANK()` dão a posição de cada segmento nas duas réguas e a diferença entre elas.

```sql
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
    ROUND(100 * piso, 1)                                AS piso_pct,
    ROUND(100 * regua_avaliadas, 1)                     AS regua_avaliadas_pct,
    ROUND(100 * regua_oficial, 1)                       AS regua_oficial_pct,
    RANK() OVER (ORDER BY regua_oficial DESC)           AS posicao_oficial,
    RANK() OVER (ORDER BY regua_avaliadas DESC)         AS posicao_avaliadas,
    RANK() OVER (ORDER BY regua_oficial DESC)
      - RANK() OVER (ORDER BY regua_avaliadas DESC)     AS posicoes_que_muda
FROM reguas
ORDER BY posicao_avaliadas;
```

O resultado está em [`resultados/10_duas_reguas_por_segmento.csv`](resultados/10_duas_reguas_por_segmento.csv). Três segmentos perdem 10 posições ou mais com a troca: bancos e financeiras, bancos de dados e cadastros de consumidores e empresas de recuperação de crédito. A maior subida é a de transporte terrestre, que vai do 21º para o 12º lugar.

As consultas de `00` a `09` respondem às perguntas de apoio: volume e indicadores por segmento, tempo de resposta, empresas dos 3 maiores segmentos, problemas mais citados, idade, estado, mês e a base do comparador do painel. A `11` entrega as contagens por empresa que o bootstrap usa. Como o SQLite não tem função de mediana, a `02` numera as respostas de cada segmento com `ROW_NUMBER() OVER (PARTITION BY segmento ORDER BY tempo_resposta)` e tira a média das linhas do meio.

## Quanto confio nesses números

Com tantas reclamações avaliadas, o intervalo de Wilson para a taxa geral vai de 37,61% a 37,78%. Ele parte do princípio de que cada reclamação é um sorteio independente, e isso não vale aqui: reclamações contra a mesma empresa tendem a ter o mesmo desfecho. Por isso o intervalo que uso reamostra empresas. São 4.000 reamostragens dos 1.881 pares de empresa e segmento, e o intervalo de 95% da taxa geral fica entre 32,2% e 43,4%, uma faixa bem mais larga, que mostra o quanto o total depende de quais empresas estão na base.

O mesmo bootstrap, feito dentro de cada segmento, dá o intervalo de cada linha do gráfico e o intervalo de posição no ranking ([`resultados/12_intervalos_por_segmento.csv`](resultados/12_intervalos_por_segmento.csv)). Para bancos e financeiras, a taxa entre quem avaliou fica entre 23,6% e 29,8%; a posição fica entre 6º e 12º pela régua oficial e entre 19º e 25º pela de quem avaliou. As duas faixas de posição não se cruzam.

Para saber se as réguas concordam na ordem dos segmentos, calculei a correlação de Spearman entre elas nos 28 segmentos com 10 mil reclamações ou mais: 0,69, com p < 0,001 num teste de permutação de 20.000 sorteios. Elas apontam na mesma direção, com folga suficiente para trocar setores grandes de lugar.

Para a comparação entre setores ser justa, todos usam os mesmos 12 meses e a mesma definição de avaliada, e só entram os segmentos com 10 mil reclamações ou mais. No ranking de empresas, o mínimo é de 1.000 reclamações e 100 avaliações.

## O que mais a base respondeu

<!-- CONCLUSOES:INICIO -->
1. Duas réguas: entre os consumidores que avaliaram, 37,7% tiveram o problema resolvido (intervalo de 95% de 32,2% a 43,4%, reamostrando empresas). O índice no método oficial dá 80,9% porque conta como resolvido quem não avaliou; ele é o teto do que é possível, e o piso é 11,5%. Nos 28 segmentos com 10 mil reclamações ou mais, as duas réguas concordam só em parte na ordem (Spearman 0,69, p < 0,001): Bancos, Financeiras e Administradoras de Cartão passa do 8º para o 22º lugar.
2. Volume: foram 4.278.888 reclamações finalizadas de dez/25 a nov/26, envolvendo 1.875 empresas. O segmento Bancos, Financeiras e Administradoras de Cartão sozinho tem 41,8% delas, e os 3 maiores segmentos somam 55,4%. O volume mensal passou de 275 mil em dez/25 para 383 mil em nov/26, com pico de 432 mil em jul/26.
3. Solução: pelo índice no método oficial, recalculado aqui (quem não avalia conta como resolvida), 80,9% foram resolvidas. Só 30,6% dos consumidores avaliaram, e entre eles 37,7% disseram que o problema foi resolvido. A nota média foi 2,40 (de 1 a 5) e 55,7% das notas foram 1.
4. Diferença entre segmentos (com 10 mil reclamações ou mais): Operadoras de Telecomunicações (Telefonia, Internet, TV por assinatura) tem a maior taxa de resolvidas entre as avaliadas, 68,8% (nota 3,39); Provedores de Conteúdo e Outros Serviços na Internet tem a menor, 10,0% (nota 1,59).
5. Tempo: as empresas responderam 95,3% das reclamações, em média em 6,2 dias, e 40,3% das respostas saíram em até 5 dias. Por segmento, a média vai de 3,2 dias (Bancos de Dados e Cadastros de Consumidores) a 8,4 dias (Comércio Eletrônico e Farmácias).
6. Dentro de Bancos, Financeiras e Administradoras de Cartão, entre as 10 empresas com mais reclamações no período, a parte de reclamações marcadas como resolvidas por quem avaliou vai de 16,8% (Banco Santander) a 35,9% (Caixa Econômica Federal). Avaliar é opcional e quem avalia pode não representar todos os clientes; o número descreve esta base e não mede a qualidade geral do atendimento de cada empresa.
7. Problema mais citado: "Cálculo de juros, saldo devedor (contestação, solicitação de histórico, dúvidas)", com 8,7% das reclamações e 16,1% de resolvidas entre as avaliadas. Por idade, a menor taxa é a da faixa até 20 anos (29,6%); as outras faixas ficam entre 36,4% e 39,2%. Por UF, a taxa vai de 34,0% (TO) a 41,0% (DF e ES).
<!-- CONCLUSOES:FIM -->

A lista sai de `resultados/conclusoes.md`, escrita pelo script.

## Onde esta base pode enganar

- Avaliar é opcional. Nas 354 empresas com 1.000 reclamações ou mais, a parte de clientes que avalia e a taxa de resolvidas andam juntas (Spearman 0,32, p < 0,001). Quem fica calado pode ter tido outro desfecho, e o bootstrap não cobre esse viés: ele mede só a variação entre empresas.
- No recálculo do índice oficial, reclamações sem resposta da empresa entram como não avaliadas. O número pode diferir do que a plataforma mostra na página de cada empresa.
- O segmento é o principal segmento da empresa reclamada, e não o assunto da reclamação. Um banco que também vende seguro aparece inteiro em bancos.
- O mês é o da finalização da reclamação, e não o da abertura.
- A nota (1 a 5) só existe quando o consumidor avalia, e o tempo de resposta só quando a empresa responde. Os poucos tempos negativos viraram vazio, e as linhas com nota sem marcação de resolvida ou não resolvida ficam fora das taxas. O `analise.py` imprime essas contagens mês a mês.
- De out/2026 em diante o arquivo mudou de formato e não tem dicionário próprio. Se a Senacon publicar um, vale conferir a ligação que fiz entre as colunas.
- A página descreve a base. Ela não explica por que um setor resolve mais que outro e não mede a qualidade geral de atendimento de nenhuma empresa.

## Escolhas que fiz no caminho

Escolhi a régua de quem avaliou como principal porque é a única que vem de uma resposta do consumidor. Mesmo assim, mantive a oficial ao lado em todas as tabelas e no painel, para quem lê poder discordar de mim com os dois números na mão.

O primeiro intervalo que calculei foi o de Wilson. Saiu com menos de um décimo de ponto para cada lado, e desconfiei: ele trata como independentes milhares de reclamações contra a mesma empresa, atendidas pela mesma equipe e pelas mesmas regras. Troquei por um bootstrap que sorteia empresas. O intervalo ficou dezenas de vezes mais largo, e é esse que vai para a primeira tela deste README.

O ambiente que eu usava não tinha scipy. Em vez de instalar mais uma dependência, fiz o bootstrap com numpy e calculei os p-valores por permutação, que só precisam de sorteio e contagem. A semente é fixa, então os números se repetem a cada execução.

A leitura dos arquivos deu mais trabalho do que a análise. De out/2026 em diante o cabeçalho veio em minúsculas e sem acento, a data em dia/mês/ano e "Sim/Não" no lugar de "S/N". Sem dicionário novo, liguei as colunas pelo nome e pelo conteúdo. Também juntei empresas que mudaram de nome quando a própria base cita o nome antigo, como "meutudo (Antiga Parati Financeira)".

Uma coisa não deu certo: automatizar o download inteiro. O zip de maio/2026 traz um .7z dentro, e o de junho/2026 usa uma compressão que o módulo `zipfile` do Python não abre. Esses dois meses ainda precisam do 7-Zip, à mão.

## Se eu tivesse mais uma semana

- Modelar quem avalia: usar faixa etária, estado, tempo de resposta e empresa para estimar a chance de avaliar e reponderar a taxa, em vez de só mostrar piso e teto.
- Trocar o ranking de empresas por um gráfico de funil (taxa contra número de avaliações), que mostra quem está fora do esperado para o próprio tamanho.
- Acompanhar a posição dos segmentos mês a mês, para ver se a diferença entre as réguas se mantém.
- Ler o .7z com uma biblioteca e tirar o passo manual do download.

## Rodar de novo

Precisa de Python 3.9 ou mais novo com pandas, numpy e matplotlib, e do [7-Zip](https://www.7-zip.org/) para dois meses. Baixe os 12 arquivos para `dados/` (PowerShell, dentro da pasta do projeto). O site às vezes responde com erro 504, e o `--retry` tenta de novo:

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
$7z = "C:\Program Files\7-Zip\7z.exe"
& $7z e dados\finalizadas_2026-05.zip -odados\tmp -y
& $7z e (Get-ChildItem dados\tmp\*.7z).FullName -odados\tmp -y
Move-Item (Get-ChildItem dados\tmp\*.csv).FullName dados\finalizadas_2026-05.csv
Remove-Item dados\tmp -Recurse
& $7z e dados\finalizadas_2026-06.zip -odados\tmp -y
Move-Item (Get-ChildItem dados\tmp\*.csv).FullName dados\finalizadas_2026-06.csv
Remove-Item dados\tmp -Recurse
```

Depois, `python -I analise.py` monta o banco SQLite em `dados/`, roda as consultas e gera `resultados/`, `graficos/` e `painel.html`. Para refazer só as contas com o banco já montado, use `python -I analise.py --usar-banco`. O `python conferir_numeros.py` confere se cada número dos textos aparece nos arquivos de `resultados/`.

## Fonte e licenças

Dados: [Consumidor.gov.br, Dados Abertos](https://www.consumidor.gov.br/pages/dadosabertos/externo/), da Secretaria Nacional do Consumidor (Senacon, Ministério da Justiça e Segurança Pública). A página do Consumidor.gov.br não nomeia uma licença; o mesmo conjunto no [dados.gov.br](https://dados.gov.br/dados/conjuntos-dados/reclamacoes-do-consumidor-gov-br1) informa "Creative Commons Attribution" (CC BY), dentro da Política de Dados Abertos do Executivo federal ([Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm)). Uso livre com crédito à fonte. As regras do índice e das colunas vêm do "Dicionário de Dados - Atualizado", versão 2 (09/09/2016). O repositório guarda só resultados agregados; os arquivos mensais ficam em `dados/`, fora do Git.

Código: [licença MIT](LICENSE).

Ferramentas: SQL (SQLite), Python (pandas, numpy, matplotlib), HTML, CSS e JavaScript sem biblioteca.
