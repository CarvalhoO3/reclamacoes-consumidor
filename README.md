# Reclamações de consumidores: quem resolve e em quanto tempo

Projeto de portfólio de análise de dados com os dados abertos do Consumidor.gov.br, a plataforma pública em que o consumidor reclama direto com a empresa.

**[Ver o painel](https://carvalhoo3.github.io/reclamacoes-consumidor/painel.html)**

![Resolvidas entre as avaliadas por segmento](graficos/solucao_por_segmento.png)

## Pergunta de negócio

Quais setores e empresas resolvem melhor as reclamações dos clientes, e quanto tempo levam?

1. Quantas reclamações cada segmento de mercado recebe.
2. Quanto cada segmento resolve e qual nota de satisfação recebe.
3. Quanto tempo as empresas levam para responder.
4. Dentro dos 3 maiores segmentos, como se saem as empresas com mais reclamações.
5. Quais problemas aparecem mais.
6. Se o resultado muda por faixa etária, estado ou mês.

E um painel para um gestor de atendimento comparar o próprio segmento com os outros.

## Dados

- **Fonte:** [Consumidor.gov.br, Dados Abertos](https://www.consumidor.gov.br/pages/dadosabertos/externo/), da Secretaria Nacional do Consumidor (Senacon, Ministério da Justiça). O mesmo conjunto aparece em [dados.gov.br](https://dados.gov.br/dados/conjuntos-dados/reclamacoes-do-consumidor-gov-br1).
- **Licença:** Creative Commons Attribution (CC BY), conforme a [página do conjunto no dados.gov.br](https://dados.gov.br/dados/conjuntos-dados/reclamacoes-do-consumidor-gov-br1). Uso livre com crédito à fonte.
- **Dicionário de dados:** "Dicionário de Dados - Atualizado", versão 2 (09/09/2016), na lista de publicações do Consumidor.gov.br. Em dez/2026 é o único dicionário publicado lá: os arquivos até set/2026 seguem os nomes de colunas dele. O novo formato de out/2026 em diante não tem dicionário próprio publicado; as colunas novas foram ligadas às antigas pelo nome e pelo conteúdo (veja "Mudança de formato"). É do dicionário a regra do índice de solução e das colunas de nota e tempo.
- **Arquivos usados:** 12 arquivos mensais de reclamações finalizadas, de dez/2025 a nov/2026 (os últimos 12 meses completos publicados).
- **Colunas guardadas:** UF, faixa etária, data de finalização, tempo de resposta, empresa, segmento de mercado, grupo de problema, problema, se foi respondida, avaliação e nota. O resto do arquivo não entra no banco.
- **Filtros de tamanho:** segmentos entram nas tabelas com 1.000 reclamações ou mais; a comparação entre segmentos nas conclusões usa só os de 10 mil ou mais; no ranking de empresas, 1.000 reclamações e 100 avaliações ou mais; no comparador do painel, empresas com 300 reclamações ou mais.

A base bruta (mais de 130 MB em zip) não vai para o repositório. Ficam só os resultados agregados.

## O que foi feito

1. **Leitura em partes:** cada arquivo mensal é lido em blocos de 200 mil linhas, só com as colunas usadas, e gravado num banco SQLite.
2. **Conferência dos dados:** o script conta, mês a mês, linhas fora do mês, respondidas sem tempo, avaliadas sem nota, avaliações com valor estranho e tempos negativos, e mostra tudo na tela antes das contas.
3. **10 consultas SQL comentadas** na pasta [`sql/`](sql/):
   - `00_visao_geral.sql`: totais, respondidas, avaliadas, índice no método oficial (recalculado), resolvidas entre avaliadas, nota e tempo
   - `01_volume_por_segmento.sql`: reclamações e empresas por segmento
   - `02_indicadores_por_segmento.sql`: solução, nota e tempo (média e mediana) por segmento
   - `03_tempo_resposta.sql`: quantas respostas saíram em cada dia, de 0 a 11 ou mais
   - `04_empresas_top3_setores.sql`: as 10 empresas com mais reclamações nos 3 maiores segmentos
   - `05_problemas.sql`: os 10 problemas mais citados
   - `06_faixa_etaria.sql` e `07_uf.sql`: resultado por idade e por estado
   - `08_mensal.sql`: volume e solução mês a mês
   - `09_empresas_por_segmento.sql`: todas as empresas com 300 reclamações ou mais, para o painel
4. **Gráficos** em [`graficos/`](graficos/), feitos com matplotlib.
5. **Painel interativo** de uma página: [`painel.html`](painel.html) ([ver online](https://carvalhoo3.github.io/reclamacoes-consumidor/painel.html)). Os gráficos são desenhados no navegador a partir dos resultados das consultas, sem biblioteca externa: dá para trocar a medida (resolvidas, nota, tempo, volume), ver idade, estado ou mês, e escolher um segmento para comparar com a média geral, com busca e ordenação das empresas. Sem JavaScript, a página mostra as imagens e os números. O `analise.py` monta o painel a partir do modelo `painel_modelo.html`.
6. Os resultados de cada consulta ficam em CSV na pasta `resultados/`, e os números do texto em `resultados/numeros.json`.

## Cuidados nas contas

- **Duas réguas de solução.** O índice no método oficial (recalculado) segue a regra da plataforma: conta como resolvida a reclamação que o consumidor não avaliou. Como a maioria não avalia, esse índice fica alto. Neste recálculo, reclamações sem resposta da empresa também entram como não avaliadas, então o número pode diferir do que a plataforma mostra na página de cada empresa; por isso o painel mostra a parte respondida ao lado. Por isso a régua principal aqui é outra: das reclamações que o consumidor avaliou, quantas ele marcou como resolvidas. As duas aparecem nas tabelas.
- **Viés de quem avalia.** Avaliar é opcional. Quem avalia pode ser diferente de quem não avalia, então a taxa entre avaliadas não representa todos os consumidores. Os números mostram associação, não causa.
- **Nota e tempo só onde existem.** A nota (1 a 5) só existe quando o consumidor avalia, e o tempo de resposta só quando a empresa responde.
- **Mudança de formato.** A partir de out/2026 os arquivos vêm com cabeçalho em minúsculas e sem acento, data no formato dia/mês/ano, "Sim/Não" em vez de "S/N" e alguns nomes escritos de outro jeito. O script padroniza tudo antes de gravar.
- **Empresas que mudaram de nome.** Quando a própria base cita o nome antigo (por exemplo, "meutudo (Antiga Parati Financeira)"), as linhas com o nome antigo foram juntadas ao nome novo. "Cartões Itaú (atual Banco Itaú Unibanco)" foi juntado a "Banco Itaú Unibanco".
- **Valores fora do esperado.** Dois tempos de resposta negativos (jun/2026) viraram vazio. Cinco linhas têm nota mas não têm a marcação de resolvida ou não resolvida; elas ficam fora das taxas.
- **Arquivos compactados.** O zip de maio/2026 traz um arquivo .7z dentro, e o de junho/2026 usa um tipo de compressão que o Python não abre. Esses dois meses precisam ser extraídos com o 7-Zip antes (veja "Como rodar").

## Conclusões

Números gerados pelo `analise.py` (também em `resultados/conclusoes.md`):

<!-- CONCLUSOES:INICIO -->
1. Volume: foram 4.278.888 reclamações finalizadas de dez/25 a nov/26, envolvendo 1.875 empresas. O segmento Bancos, Financeiras e Administradoras de Cartão sozinho tem 41,8% delas, e os 3 maiores segmentos somam 55,4%. O volume mensal passou de 275 mil em dez/25 para 383 mil em nov/26, com pico de 432 mil em jul/26.
2. Solução: pelo índice no método oficial, recalculado aqui (quem não avalia conta como resolvida), 80,9% foram resolvidas. Só 30,6% dos consumidores avaliaram, e entre eles 37,7% disseram que o problema foi resolvido. A nota média foi 2,40 (de 1 a 5) e 55,7% das notas foram 1.
3. Diferença entre segmentos (com 10 mil reclamações ou mais): Operadoras de Telecomunicações (Telefonia, Internet, TV por assinatura) tem a maior taxa de resolvidas entre as avaliadas, 68,8% (nota 3,39); Provedores de Conteúdo e Outros Serviços na Internet tem a menor, 10,0% (nota 1,59).
4. Tempo: as empresas responderam 95,3% das reclamações, em média em 6,2 dias, e 40,3% das respostas saíram em até 5 dias. Por segmento, a média vai de 3,2 dias (Bancos de Dados e Cadastros de Consumidores) a 8,4 dias (Comércio Eletrônico e Farmácias).
5. Dentro de Bancos, Financeiras e Administradoras de Cartão, entre as 10 empresas com mais reclamações no período, a parte de reclamações marcadas como resolvidas por quem avaliou vai de 16,8% (Banco Santander) a 35,9% (Caixa Econômica Federal). Avaliar é opcional e quem avalia pode não representar todos os clientes; o número descreve esta base e não mede a qualidade geral do atendimento de cada empresa.
6. Problema mais citado: "Cálculo de juros, saldo devedor (contestação, solicitação de histórico, dúvidas)", com 8,7% das reclamações e 16,1% de resolvidas entre as avaliadas. Por idade, a menor taxa é a da faixa até 20 anos (29,6%); as outras faixas ficam entre 36,4% e 39,2%. Por UF, a taxa vai de 34,0% (TO) a 41,0% (DF e ES).
<!-- CONCLUSOES:FIM -->

## Como rodar

Precisa de Python 3.9 ou mais novo, com pandas e matplotlib, e do [7-Zip](https://www.7-zip.org/) para dois meses:

```
python -m pip install pandas matplotlib
```

O `-I` nos comandos abaixo faz o Python ignorar pacotes instalados só para o seu usuário. Se aparecer "No module named pandas", instale num ambiente virtual (`python -m venv .venv`, ative e rode o pip de novo) ou rode sem o `-I`.

Baixe os 12 arquivos para a pasta `dados/` (PowerShell, dentro da pasta do projeto). O site às vezes responde com erro 504; o `--retry` tenta de novo:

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

Extraia maio e junho com o 7-Zip (maio tem um .7z dentro do zip):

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

Depois rode (leva uns 4 minutos):

```
python -I analise.py
```

O comando gera `graficos/`, `resultados/` e `painel.html`.

## Ferramentas

SQL (SQLite), Python, pandas, matplotlib, HTML/CSS/JavaScript.
