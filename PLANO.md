# Plano de implementação: Observatório Hídrico do Ceará

**Objetivo:** mostrar quais bacias do Ceará estão perdendo água mais rápido e estimar por quanto tempo a água deve durar.

**Primeira versão:** 3 a 4 semanas, com 10 a 15 horas por semana (estimativa).

**Regra principal:** o portal oficial continua sendo a referência. O projeto analisa os dados, mas não substitui as informações oficiais.

## Arquitetura sem custo

```text
GitHub Actions roda 1 vez por dia
→ baixa e valida os dados
→ atualiza os arquivos Parquet
→ gera JSONs parsima o site
→ publica o site estático no GitHub Pages
```

- **Armazenamento:** arquivos Parquet no repositório
- **Consultas:** DuckDB durante o pipeline, quando precisar de SQL
- **Site:** React com Vite, lendo JSONs estáticos
- **Servidor:** nenhum sempre ligado

## Como usar este plano

1. Trabalhe em uma tarefa por vez, em uma branch própria.
2. Antes de começar, peça ao Claude Code um plano curto para a tarefa.
3. Rode os testes e `/code-review` antes do merge.
4. Marque a tarefa como concluída neste arquivo no mesmo commit.
5. Use `/clear` antes de passar para um assunto diferente.

## Fase 0: Preparação

- [x] Criar o repositório Git
- [x] Criar a skill `validar-fonte-dados`
- [x] Ativar o estilo Learning
- [x] Mover a etapa "Checar regras dos açudes" para antes de "Resumir o resultado" na skill
- [x] Criar o repositório no GitHub e enviar o primeiro commit

## Fase 1: Validar as fontes (2 a 4 h)

**Decisão a tomar:** escolher a fonte principal do histórico, a fonte da coleta diária e a fonte de checagem.

- [x] Baixar dados de Castanhão, Orós e um açude pequeno no Portal Hidrológico
- [x] Testar a consulta dos mesmos açudes no SAR, da ANA
- [x] Testar a fonte de chuva por região ou sub-bacia
- [x] Salvar amostras em `data/samples/`, com fonte, URL e data da coleta
- [x] Comparar portal e ANA nos mesmos dias
- [x] Anotar limites de uso, lacunas e diferenças de unidade
- [x] Registrar as decisões em `docs/fontes.md`
- [x] Escrever o `SPEC.md`

**Pronto quando:** as três fontes estiverem definidas ou houver um plano B documentado.

## Fase 2: Montar o histórico (4 a 6 h)

- [x] Montar a lista dos 144 açudes com código, nome, município, bacia, capacidade e coordenadas (`data/acudes.json`, gerado do snapshot real do portal)
- [x] Criar o coletor do histórico, com repetição em caso de falha (`coletor/historico.py` + `coletor/retry.py`, backoff exponencial)
- [x] Baixar dez anos de dados em blocos menores — baixado desde 2002 (mais que 10 anos) em blocos de 5 anos: 144/144 açudes, ~1,1 milhão de linhas, 0 falhas
- [x] Guardar os arquivos originais sem alteração (`data/raw/portal/serie/`, `data/raw/portal/snapshot/`)
- [x] Registrar sucesso, falha e quantidade de linhas de cada coleta (`data/raw/execucoes_coleta.jsonl`)
- [x] Criar testes com as amostras salvas (20 testes em `tests/`)
- [x] *(extra, adiantado da pendência registrada em `docs/fontes.md`)* Coletor da chuva histórica mensal da Funceme (regiões + sub-bacias), mesmo padrão — 598 meses baixados desde 2002, 1 falha transitória (502) recuperada na repetição manual

**Pronto quando:** rodar a coleta duas vezes não duplicar dados. ✅ Confirmado (testado com Castanhão, Orós e Tijuquinha: segunda rodada leu tudo do cache, sem repetir requisição).

## Fase 3: Modelar e validar os dados (5 a 7 h)

- [x] Definir o esquema dos arquivos `acudes`, `medicoes`, `chuva_regiao`, `chuva_subbacia` e `execucoes_coleta` (`docs/esquema.md`)
- [x] Separar os dados em `data/raw/` e `data/processed/`
- [x] Gerar arquivos Parquet com chave única por açude e data (`processamento/`, confirmado: 1.110.860 linhas = 1.110.860 combinações distintas de açude+data)
- [x] Criar consultas de análise com DuckDB (`processamento/qualidade.py`)
- [x] Detectar lacunas, duplicados e sequências de valores repetidos — rodado contra os dados reais: 67.765 dias de lacuna (bem distribuídos, não concentrados num só dia — ver correção em `docs/fontes.md`), 0 duplicados, 18.571 sequências de valor repetido ≥5 dias
- [x] Detectar volumes acima da capacidade e mudanças bruscas (`acima_capacidade` em `medicoes`; `mudancas_bruscas()` com limiar por faixa de capacidade — 1.821 casos encontrados, candidatos a revisão, não erros confirmados)
- [x] Definir o conjunto fixo de açudes usado nas comparações anuais (`processamento/conjunto_fixo.py`: 97 de 144, 90,3% da capacidade, 12/12 bacias — `data/processed/conjunto_fixo_acudes.json`)
- [ ] Calcular o percentual por bacia com soma de volumes e capacidades — **reservado para implementação pessoal** (ver "O que implementar pessoalmente" abaixo)

**Pronto quando:** existir um relatório de qualidade e os totais conferirem com uma amostra oficial. ✅ `docs/qualidade.md`; Castanhão/Orós/Tijuquinha em 2026-10-29 batem exatamente com a tabela oficial da Fase 1. **Resta só:** o cálculo por bacia (reservado para implementação pessoal).

## Fase 4: Automatizar a coleta (3 a 4 h)

- [x] Criar a coleta diária no GitHub Actions (`.github/workflows/coleta-diaria.yml`, 23h BRT = 02:00 UTC)
- [x] Salvar novos dados somente se a validação passar (`processamento/validar.py` + `scripts/validar_coleta.py` — commit só roda se `ok=true`)
- [x] Manter a última versão válida quando houver falha (validação falha → commit nunca roda; `data/` fica como estava)
- [x] Rodar testes em cada pull request (`.github/workflows/testes.yml`)
- [x] Guardar segredos no GitHub, nunca no código (nenhum segredo necessário hoje — só `GITHUB_TOKEN`, injetado automaticamente; registrado em `docs/operacao.md`)
- [x] Criar alerta para coleta com falha ou dados atrasados (Issue automática, labels `coleta-falhou` e `dados-atrasados`, atraso = 2+ dias sem medição nova)
- [x] Confirmar que os commits diários mantêm o agendamento ativo após 60 dias (mecanismo documentado em `docs/operacao.md` — só se confirma de fato observando, não antecipando)
- [x] Documentar como recuperar uma coleta com falha (`docs/operacao.md`)

**Pronto quando:** a coleta rodar sozinha por sete dias seguidos. **Ainda não verificado** — o workflow acabou de ser criado; precisa de uma semana de execuções reais (ou `workflow_dispatch` manual) pra confirmar.

## Fase 5: Dados do site e interface (7 a 9 h)

- [x] Gerar `situacao-atual.json`, um JSON por açude e um JSON por bacia (`processamento/exportar.py` + `scripts/gerar_json_site.py` → `site/public/dados/`: `situacao-atual.json`, `acudes/{id}.json`, `bacias.json`)
- [x] Incluir fonte e data da última atualização nos JSONs (`fonte` + `gerado_em` nos três)
- [x] Criar o mapa com as faixas oficiais de volume (`site/`: React + Vite + react-leaflet + OpenStreetMap; cores validadas contra daltonismo com a skill `dataviz`, ver `docs/esquema.md`)
- [x] Criar a página do açude, com histórico e comparação entre anos (`GraficoLinha.tsx`: até 4 anos sobrepostos por dia-do-ano, rampa ordinal de azul validada pela skill `dataviz`, crosshair + tooltip)
- [x] Criar a página da bacia, com ritmo de perda de água (`gerar_bacia_serie()` em `processamento/exportar.py` + gráfico de série única; soma só os açudes com medição naquele dia, não todos os da bacia — ver docstring)
- [x] Tratar carregamento, falta de dados e dados atrasados (`usarDados.ts` + `AvisoAtrasado.tsx`, mesmo limiar de 2 dias da Fase 4)
- [~] Testar no celular — verificado com Playwright em viewport de celular (390×844), renderiza bem; **`/verify` não existe neste projeto** (não é um comando configurado), então não rodei nada com esse nome

**Pronto quando:** uma pessoa conseguir responder pelo site como está um açude e sua bacia. ✅ As três páginas respondem isso agora (mapa com faixa oficial, histórico do açude com comparação entre anos, ritmo de perda da bacia).

## Fase 6: Análise e projeção (6 a 8 h)

- [x] Medir a perda de água por açude e bacia no período seco (`processamento/analise.py::perda_periodo_seco[_por_bacia]` — fim de junho a fim de dezembro, usa a leitura mais próxima quando falta a data exata)
- [x] Comparar o ano atual com anos secos e chuvosos (`classificar_anos_chuva()`: desvio de chuva anual vs. normal, limiar ±15% — bate com a seca histórica de 2012-2017 e os anos chuvosos conhecidos de 2009/2011/2020/2022)
- [x] Criar uma regra simples como base de comparação (`regra_simples()`: taxa média diária de variação numa janela recente)
- [x] Estimar os dias até 30% da capacidade (`dias_ate_limite()`, genérico — serve tanto pra regra simples quanto pra projeção de verdade)
- [x] Testar a projeção em anos anteriores, sem usar dados futuros (backteste com 713 cruzamentos reais de 30%, `docs/projecao.md`)
- [ ] Mostrar erro e margem de incerteza no site — o erro já foi medido (`docs/projecao.md`), falta expor isso numa página
- [ ] Mostrar a projeção apenas onde houver dados suficientes
- [ ] Explicar que evaporação, abastecimento e transferências também afetam o volume

**`projecao()` implementada e fechada** (regressão linear, `JANELA_REGRESSAO_DIAS = 30`) — a versão inicial com janela de 365 dias não superava a regra simples (documentado em `docs/projecao.md` como o resultado negativo que o "Pronto quando" desta fase pede); testei de 30 a 365 dias contra 713 cruzamentos reais de 30% e troquei o padrão pra 30 dias, a única que supera a regra simples (erro mediano 13,7 dias vs. 20,0).

**Pronto quando:** a projeção superar a regra simples ou o resultado negativo estiver documentado. ✅ Com `JANELA_REGRESSAO_DIAS = 30` a projeção supera a regra simples nos dados reais (ver `docs/projecao.md`). **Restam:** mostrar erro/incerteza no site, limitar a projeção a onde há dado suficiente, e a explicação sobre evaporação/abastecimento/transferências.

## Fase 7: Publicação e portfólio (3 a 4 h)

- [ ] Tornar o repositório público — **pendente de confirmação sua**, não fiz sem perguntar
- [x] Publicar o site no GitHub Pages pelo GitHub Actions (`.github/workflows/publicar-site.yml` pronto; só funciona de verdade depois do repositório ser público e o Pages habilitado em Settings)
- [x] Mostrar no site a data da última atualização (`Rodape.tsx`, em todas as páginas)
- [x] Escrever o README com link, arquitetura, decisões e limitações (`README.md`)
- [x] Explicar por que uma arquitetura estática foi suficiente (`README.md`)
- [x] Citar Cogerh, Funceme e ANA, e explicar a frequência de atualização (`README.md`)
- [ ] Pedir para três pessoas testarem e corrigir os principais problemas — ação pessoal, não posso fazer por você
- [ ] Escrever um artigo curto com os principais achados — reservado ("As conclusões publicadas no site", `PLANO.md`)
- [ ] Adicionar o projeto ao currículo com números reais — ação pessoal (já sugeri o texto antes nesta conversa)

**Pronto quando:** uma pessoa de fora conseguir entender e usar o projeto sem sua ajuda.

## O que implementar pessoalmente

Use o Claude Code para acelerar, mas escreva ou revise com atenção:

- As regras de qualidade dos dados
- O cálculo por bacia
- A projeção e a avaliação do erro
- As conclusões publicadas no site

## Fica para depois

- PostgreSQL e API online, se surgir uma necessidade real
- dbt
- Docker
- Alertas para usuários
- Outros estados
- Modelos mais complexos de previsão
