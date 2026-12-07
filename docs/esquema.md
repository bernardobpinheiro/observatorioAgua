# Esquema dos dados processados

Define as colunas, tipos e chaves dos arquivos que a Fase 3 vai gerar em
`data/processed/` (um Parquet por tabela), a partir do que já está em
`data/raw/` (JSON original da Fase 2, sem alteração). Nomes de campo em
português, consistentes com o que o coletor já usa (`coletor/portal_hidrologico.py`,
`coletor/funceme.py`) e com o `SPEC.md`.

Tipos usados no sentido do DuckDB/Parquet: `INTEGER`, `DOUBLE`, `DATE`,
`TIMESTAMP`, `BOOLEAN`, `VARCHAR`.

## `acudes`

Lista mestre dos 144 reservatórios monitorados. Uma linha por açude —
não é série temporal. Gerada a partir de um snapshot único do Portal
Hidrológico (hoje: `data/raw/portal/snapshot/2026-11-23.json`).

| Coluna | Tipo | Observação |
|---|---|---|
| `id` | INTEGER | chave primária — id do Portal Hidrológico |
| `nome` | VARCHAR | |
| `municipio` | VARCHAR | |
| `bacia` | VARCHAR | `regiao_hidrografica` da fonte (12 valores possíveis) |
| `capacidade_hm3` | DOUBLE | **capacidade de referência do projeto** — usada para calcular `volume_perc` em `medicoes`, não o valor "%" de nenhuma fonte (ver `docs/fontes.md`, divergência Portal × ANA) |
| `latitude` | DOUBLE | |
| `longitude` | DOUBLE | |
| `ano_construcao` | INTEGER, pode ser nulo | não está no `SPEC.md` original, mas já vem de graça no snapshot e resolve um problema real: sem ele, não dá pra distinguir "açude não existia ainda" de "falha de coleta" ao checar lacunas (ver `medicoes` abaixo) |

**Chave única:** `id`.

## `medicoes`

Série diária por açude. Esta é a tabela que mistura dados de duas
fontes diferentes por coluna: os valores originais do Portal Hidrológico
e um valor calculado por nós.

| Coluna | Tipo | Observação |
|---|---|---|
| `acude_id` | INTEGER | chave estrangeira para `acudes.id` |
| `data` | DATE | |
| `nivel_m` | DOUBLE | cota, direto da fonte |
| `volume_hm3` | DOUBLE | direto da fonte |
| `volume_perc_fonte` | DOUBLE | o "%" que a própria série do Portal retorna — guardado só para auditoria/comparação, **não é o campo oficial** |
| `volume_perc` | DOUBLE | **calculado por nós:** `volume_hm3 / acudes.capacidade_hm3 * 100` — é este o campo que o resto do pipeline deve usar |
| `acima_capacidade` | BOOLEAN | **calculado por nós:** `volume_hm3 > acudes.capacidade_hm3` |

**Chave única:** (`acude_id`, `data`).

**Duas decisões que valem explicação:**

1. **Por que `volume_perc` é recalculado e não copiado da fonte:** o `SPEC.md` já decidiu isso na Fase 1 — a capacidade cadastrada de um açude pode ser revisada ao longo dos anos (ex.: estudo de batimetria do Orós). Se o "%" de cada dia foi calculado pela fonte com a capacidade vigente *naquele momento*, uma série de 24 anos pode estar misturando denominadores diferentes sem avisar. Calculando nós mesmos com uma única `capacidade_hm3` de referência, a série toda fica comparável.

2. **Por que existe `acima_capacidade` em vez de um campo `sangrando` (como o `SPEC.md` original sugeria):** conferi agora e o endpoint `/reservatorio-series` (histórico) **não tem** o campo `sangrando` — ele só existe no snapshot do dia (`/reservatorio-nivel`), que não baixamos para todo o histórico. `acima_capacidade` é a forma de recuperar essa mesma informação (volume > capacidade não é erro, é sangria) só com os dados que realmente temos na série histórica.

## `chuva_regiao`

Chuva mensal por região hidrográfica (12 regiões).

| Coluna | Tipo | Observação |
|---|---|---|
| `regiao_id` | INTEGER | id da Funceme |
| `nome` | VARCHAR | |
| `ano` | INTEGER | |
| `mes` | INTEGER | 1-12 |
| `chuva_mm` | DOUBLE | campo `observado` da fonte |
| `normal_mm` | DOUBLE | média histórica daquele mês |
| `desvio_mm` | DOUBLE | `chuva_mm - normal_mm` (vem pronto da fonte) |
| `min_historico_mm` | DOUBLE | extremo histórico daquele mês — informativo, não é regra de validação (ver `docs/fontes.md`) |
| `max_historico_mm` | DOUBLE | idem |

**Chave única:** (`regiao_id`, `ano`, `mes`).

## `chuva_subbacia`

Mesma estrutura de `chuva_regiao`, para as 39 sub-bacias — **com uma
diferença que não estava documentada até agora.**

| Coluna | Tipo | Observação |
|---|---|---|
| `subbacia_id` | INTEGER | id da Funceme |
| `nome` | VARCHAR | |
| `ano` | INTEGER | |
| `mes` | INTEGER | |
| `chuva_mm` | DOUBLE | |
| `normal_mm` | DOUBLE | |
| `desvio_mm` | DOUBLE | |
| `min_historico_mm` | DOUBLE | |
| `max_historico_mm` | DOUBLE | |
| `npostos` | INTEGER, pode ser nulo | **achado agora, ao escrever este esquema:** diferente do que `docs/fontes.md` registrou na Fase 1 ("periodo=mes não tem npostos"), isso só vale para `regioes` — todos os meses de `sub-bacias` que baixamos **têm** `npostos`. Provavelmente a validação da Fase 1 só testou o produto `regioes` no modo mensal. Vou corrigir essa nota em `docs/fontes.md`. |

**Chave única:** (`subbacia_id`, `ano`, `mes`).

## `execucoes_coleta`

Log de cada rodada do coletor (hoje em `data/raw/execucoes_coleta.jsonl`,
em dois formatos diferentes por fonte — esta tabela normaliza os dois).

| Coluna | Tipo | Observação |
|---|---|---|
| `fonte` | VARCHAR | `"portal_hidrologico"` ou `"funceme"` |
| `entidade` | VARCHAR | id do açude (como texto) ou produto da chuva (`"regioes"`/`"sub-bacias"`) |
| `periodo_ini` | DATE | para açude: início do bloco; para chuva: dia 1 do mês |
| `periodo_fim` | DATE | para açude: fim do bloco; para chuva: último dia do mês |
| `coletado_em` | TIMESTAMP | |
| `sucesso` | BOOLEAN | |
| `linhas` | INTEGER, pode ser nulo | nulo quando `sucesso = false` |
| `erro` | VARCHAR, pode ser nulo | nulo quando `sucesso = true` |
| `preliminar` | BOOLEAN, pode ser nulo | reservado para a Fase 4 (coleta diária) — nenhuma linha da coleta histórica usa isso, porque dado antigo não é preliminar |

**Sem chave única estrita** — é um log, pode ter mais de uma tentativa para o mesmo `(fonte, entidade, periodo_ini, periodo_fim)` em dias diferentes. A unicidade natural é `(fonte, entidade, periodo_ini, periodo_fim, coletado_em)`.

## `data/raw/` × `data/processed/`

- `data/raw/`: exatamente o que está hoje — JSON original de cada resposta da API, sem alteração, é a fonte de verdade e de auditoria.
- `data/processed/`: os Parquet acima, gerados *a partir* de `data/raw/` por um script de transformação (próximo passo, ainda não escrito). Rodar esse script de novo sempre reconstrói `data/processed/` do zero a partir de `data/raw/` — ele nunca edita o raw.

## Faixas oficiais de volume (Fase 5)

Legenda "Volume Armazenado (%)" publicada na própria página inicial do
Portal Hidrológico (`https://www.hidro.ce.gov.br/`), usada no mapa da
Fase 5 em vez de inventar faixas próprias:

| Faixa | Rótulo oficial | Cor (ícone da fonte) |
|---|---|---|
| 0 – 10% | muito crítica | cinza |
| 10,1 – 30% | crítica | vermelho |
| 30,1 – 50% | alerta | amarelo |
| 50,1 – 70% | confortável | verde |
| 70,1 – 100% | muito confortável | azul |
| vertendo (sangrando) | — | roxo |

A fonte só dá o nome do ícone, não o código de cor exato (hex/RGB).
Dois pontos independentes corroboram o meio da escala: a Resolução
CONERH nº 3/2020 usa os mesmos cortes para "alerta de escassez
hídrica" (30-50%) e "nível confortável" (50-70%).

**Cores escolhidas** (validadas com a skill `dataviz`, modo claro,
`--pairs all` — mapa é um caso onde qualquer dois marcadores podem
ficar vizinhos):

| Faixa | Cor |
|---|---|
| crítica (10,1-30%) | `#e34948` |
| alerta (30,1-50%) | `#eda100` |
| confortável (50,1-70%) | `#008300` |
| muito confortável (70,1-100%) | `#2a78d6` |

Passa todos os checks de distinção para daltonismo nessas 4. Duas
exceções documentadas, sempre acompanhadas de rótulo de texto (nunca só
a cor, seguindo a mitigação da própria skill):

- **muito crítica (0-10%):** cinza, igual a fonte usa — falha o piso de
  "croma" do validador (cinza não tem saturação suficiente pra fazer
  trabalho de identidade visual sozinho), por isso o rótulo é
  obrigatório, não decorativo.
- **vertendo:** tratado como selo/ícone sobreposto, não como uma 5ª cor
  de marcador concorrendo com as outras 4 — testado par a par, violeta
  e azul não se distinguem bem o suficiente pra conviver como cores de
  marcador equivalentes.

**Pendência:** as mesmas 4 cores em modo escuro **não passaram** no
validador (verde e amarelo próximos demais) — como o `PLANO.md` não
pede modo escuro agora, isso fica para quando/se ele for implementado.

## Duas decisões para você confirmar

1. **`acima_capacidade` substituindo `sangrando`** — é a melhor forma que encontrei de preservar a mesma informação sem ter o campo original, mas é uma decisão minha, não algo que já estava escrito em `SPEC.md`. Faz sentido pra você?
2. **`npostos` só em `chuva_subbacia`, não em `chuva_regiao`** — é assimetria real dos dados (confirmei acima), não erro meu. Vou corrigir `docs/fontes.md`. Só avisando antes de mexer num documento que já estava "fechado" da Fase 1.
