# SPEC: Observatório Hídrico do Ceará

Especificação funcional da primeira versão, com base na validação de fontes feita na Fase 1 (detalhes completos em `docs/fontes.md`).

## Objetivo

Mostrar quais bacias do Ceará estão perdendo água mais rápido e estimar por quanto tempo a água deve durar, a partir de dados públicos de nível/volume de açudes e chuva. O portal oficial (Cogerh/Funceme) continua sendo a referência; este projeto analisa os dados, não os substitui.

## Fontes de dados (decididas na Fase 1)

| Fonte | Papel | Endpoint |
|---|---|---|
| Portal Hidrológico (Cogerh/Funceme) | Principal: histórico, coleta diária e capacidade de referência | `https://www.hidro.ce.gov.br/reservatorio-nivel` e `/reservatorio-series` (API JSON não documentada) |
| SAR/ANA | Checagem de nível e volume (não de capacidade) | `https://www.ana.gov.br/sar/nordeste-e-semiarido/ceara` (exportação CSV manual; endpoint JSON ainda não identificado) |
| Funceme | Chuva por região hidrográfica e sub-bacia | `https://api1.funceme.br/rpc/v1/calendario` (API JSON não documentada) |

**Por que o Portal Hidrológico é a fonte principal:** é o único com snapshot único por dia para todos os 144 açudes monitorados, schema limpo (sem valores especiais em string) e capacidade revisada por estudo de batimetria (ver `docs/fontes.md` para o caso documentado de Orós e Tijuquinha, onde o Dnocs/ANA usa capacidade de projeto antiga).

**Risco aceito:** nenhuma das três fontes tem API pública documentada. Os endpoints foram encontrados por inspeção manual (DevTools/Network) e podem mudar sem aviso — o coletor da Fase 4 precisa falhar de forma visível (alerta), não silenciosa, se isso acontecer.

## Dados que o pipeline vai produzir

Nomes e formato exato do esquema ficam para a Fase 3; aqui só o que cada coleção representa.

- **`acudes`**: lista mestre dos reservatórios monitorados — id, nome, município, bacia, capacidade (hm³, do Portal Hidrológico), coordenadas. Gerada a partir do snapshot `/reservatorio-nivel`, sem necessidade de digitação manual.
- **`medicoes`**: série diária por açude — data, nível (m), volume (hm³), volume % **calculado por nós** a partir do volume e da capacidade de referência (não copiado direto da fonte, por causa da divergência de capacidade documentada).
- **`chuva_regiao`** e **`chuva_subbacia`**: série diária/mensal de chuva observada por região hidrográfica (12) e sub-bacia (39), com marcação de quando o dado ainda é preliminar (`npostos` baixo).
- **`execucoes_coleta`**: log de cada rodada do coletor — fonte, data, sucesso/falha, quantidade de linhas, e se a rodada aplicou algum dado preliminar que precisa ser revisto depois.

## Regras de qualidade já conhecidas (entram na Fase 3)

- Volume pode superar a capacidade quando o açude está sangrando (`sangrando: true`) — não é erro.
- Campo `volume` tem baixa resolução em açudes muito pequenos (ex.: capacidade < 1 hm³); preferir `nivel` ou recalcular `volume_perc` a partir de mais casas decimais quando disponível.
- Dados de chuva do dia atual (e possivelmente D-1, D-2) são preliminares — não usar para cálculo final sem re-coletar depois que `npostos` estabilizar.
- Lacunas de coleta podem acontecer no nível do portal inteiro (achamos uma: 2026-10-30 ausente em 3 séries simultaneamente), não só por açude.

## Fora de escopo nesta versão

PostgreSQL/API online, dbt, Docker, alertas para usuários, outros estados, modelos de previsão mais complexos — ver "Fica para depois" em `PLANO.md`.
