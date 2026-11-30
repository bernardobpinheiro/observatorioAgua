# Relatório de qualidade dos dados (Fase 3)

Gerado a partir de `data/processed/medicoes.parquet` (144 açudes, 2002 a
2026-11-30, 1.110.860 linhas), usando `processamento/qualidade.py` e
`processamento/conjunto_fixo.py`. Reproduzível com `scripts/relatorio_qualidade.py`
e `scripts/gerar_conjunto_fixo.py`.

## Lacunas

**67.765 dias faltando**, somando todos os açudes. Não é concentrado:
a cobertura (dias com dado / dias entre a primeira e a última medição
de cada açude) varia muito açude a açude.

| Cobertura | Nº de açudes (de 144) |
|---|---|
| ≥ 95% | 98 |
| ≥ 90% | 120 |
| ≥ 80% | 135 |

**Períodos de falha real do portal** (vários açudes faltando no mesmo
dia, não um problema isolado): o pior cluster é **dezembro de 2003**,
com dias de até **59 dos 144 açudes** faltando simultaneamente —
indica uma indisponibilidade real da fonte naquela época.

**Correção de uma suposição da Fase 1:** `docs/fontes.md` registrou a
lacuna de 2026-10-30 como "sistemática" a partir de uma amostra de 3
açudes. Com os 144, essa data afeta só **4 açudes**, não o portal
inteiro — já corrigido em `docs/fontes.md`.

## Duplicados

**0** — nenhuma linha duplicada de açude+data em `medicoes`. Confirma
que a deduplicação em `processamento/ler_raw.py` (necessária pelos
blocos de datas que se sobrepõem entre o teste manual da Fase 2 e a
coleta completa) funcionou sem perder nem multiplicar dados.

## Sequências de valor repetido

**18.571 sequências** de 5 dias ou mais com o mesmo `volume_hm3` exato.
Esperado, não necessariamente um problema: a Fase 1 já tinha documentado
que açudes pequenos (capacidade < 1 hm³) têm baixa resolução nesse campo
(ex.: Tijuquinha). Ainda não foi separado "baixa resolução esperada" de
"sensor realmente travado" — fica para quando alguém for usar esse
achado (ex.: ao decidir regras de alerta na Fase 4/6).

## Volumes acima da capacidade (sangria)

Calculado como `volume_hm3 > capacidade_hm3` em cada linha de `medicoes`
(campo `acima_capacidade`) — não é tratado como erro. Caso confirmado:
Caldeirões (capacidade 1,24 hm³) aparece com `acima_capacidade = true`
em novembro de 2026, mesmo caso citado em `docs/fontes.md`.

**Mudanças bruscas dia a dia:** `mudancas_bruscas()` encontrou **1.821**
casos em que `volume_perc` mudou mais que o limiar em relação ao dia
anterior, com limiar por faixa de capacidade (20pp para açudes
< 1 hm³, 10pp para 1-50 hm³, 3pp para > 50 hm³ — a motivação é a mesma
das sequências repetidas: açudes pequenos variam mais rápido em %).
São candidatos a revisão, não erros confirmados — o maior caso
(açude 36, +69pp em um dia em 2004-01-26) é plausível como enchimento
rápido após chuva forte num açude pequeno, não necessariamente um erro
de sensor.

## Conjunto fixo de açudes para comparações anuais

Regra: açude com primeira medição até 2010 **e** cobertura ≥ 90% entre
a primeira e a última medição (`processamento/conjunto_fixo.py`,
parâmetros `ano_inicio_limite=2010`, `cobertura_minima=0.90`).

- **97 de 144 açudes** (lista em `data/processed/conjunto_fixo_acudes.json`)
- **90,3%** da capacidade total dos 144 (16.409 de 18.168 hm³)
- **12 de 12 bacias** têm pelo menos um açude no conjunto

## Verificação contra amostra oficial

Comparando `medicoes` com a tabela de comparação Portal × ANA já
registrada em `docs/fontes.md` (2026-10-29):

| Açude | Campo | `docs/fontes.md` | `medicoes.parquet` | Igual? |
|---|---|---|---|---|
| Castanhão | nível / volume | 89,64 / 1869,77 | 89,64 / 1869,77 | ✅ |
| Orós | nível / volume | 198,23 / 1522,50 | 198,23 / 1522,50 | ✅ |
| Tijuquinha | nível / volume | 351,34 / 0,41 | 351,34 / 0,41 | ✅ |

Os três batem exatamente — o pipeline de leitura não introduziu
nenhuma distorção nesses pontos de referência.

## O que ainda falta na Fase 3

- Cálculo do percentual por bacia: reservado para implementação
  pessoal, conforme `PLANO.md` ("O que implementar pessoalmente").
