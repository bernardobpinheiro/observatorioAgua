# Fontes de dados

Registro das fontes testadas na Fase 1, com URL, data da coleta e decisões. Este arquivo é atualizado conforme cada fonte é testada.

## Portal Hidrológico do Ceará (Cogerh/Funceme)

- **Status:** testado em 2026-11-03, aprovado com ressalvas.
- **Base URL:** `https://www.hidro.ce.gov.br`
- **Tipo:** API JSON (não documentada publicamente, encontrada via DevTools → aba Network). Não é a API oficial anunciada, então pode mudar sem aviso.

### Endpoints encontrados

1. **Snapshot do dia, todos os reservatórios**
   `GET /reservatorio-nivel?data=YYYY-MM-DD`
   - Retorna `data.list`: um item por reservatório monitorado (144 em 2026-11-02).
   - Cada item tem `reservatorio` (id, nome, municipio, regiao_hidrografica, capacidade, latitude, longitude, ano_construcao, cota_sangria, etc.), `nivel` (valor do dia + flag `sangrando`), `volume`, `volume_perc`, `vazao`.
   - **Uso potencial:** é a fonte mais prática para montar a lista de açudes da Fase 2 (id, nome, município, bacia, capacidade, coordenadas) — não precisa digitar à mão.

2. **Série histórica de um reservatório**
   `GET /reservatorio-series?reservatorio_id={id}&data_ini=YYYY-MM-DD&data_fim=YYYY-MM-DD`
   - Retorna `data.list`: um item por dia, com `data`, `nivel`, `volume`, `volume_perc`.
   - Testado com Castanhão (id 194), Orós (id 9) e Tijuquinha (id 132), período 2026-10-01 a 2026-11-02.

### Amostras salvas

| Arquivo | Fonte/endpoint | Coletado em |
|---|---|---|
| `data/samples/portal-niveis-2026-11-02.json` | `/reservatorio-nivel?data=2026-11-02` | 2026-11-03 |
| `data/samples/portal-castanhao.json` | `/reservatorio-series?reservatorio_id=194&data_ini=2026-10-01&data_fim=2026-11-02` | 2026-11-03 |
| `data/samples/portal-oros.json` | `/reservatorio-series?reservatorio_id=9&data_ini=2026-10-01&data_fim=2026-11-02` | 2026-11-03 |
| `data/samples/portal-tijuquinha.json` | `/reservatorio-series?reservatorio_id=132&data_ini=2026-10-01&data_fim=2026-11-02` | 2026-11-03 |

### Unidades

- `nivel`: metros (cota)
- `volume`: hm³ (hectômetros cúbicos)
- `volume_perc`: percentual da capacidade (0–100)
- `capacidade`: hm³

### Achados da validação

- **Lacuna sistemática em 2026-10-30**: ausente nas três séries testadas ao mesmo tempo — indica falha de coleta do portal naquele dia, não um problema de um açude isolado. Precisa confirmar se se repete em outras janelas antes de decidir como tratar lacunas no pipeline (Fase 3).
- **`volume` com baixa resolução em açudes pequenos**: no Tijuquinha (capacidade 0,5 hm³), o campo `volume` fica igual por vários dias por arredondamento de 2 casas decimais, enquanto `nivel` muda suavemente. Não é sensor travado — é falta de precisão do campo. Preferir `nivel` ou `volume_perc` para detectar mudança real em açudes pequenos.
- **`volume > capacidade` é esperado quando `sangrando: true`** (ex.: açude Caldeirões, capacidade 1,24 hm³, volume 1,28 hm³). A regra de plausibilidade da Fase 3 precisa tolerar isso, não marcar como erro.
- **Nenhum nulo** em campos-chave (`capacidade`, `latitude`, `longitude`, `nome`) nos 144 reservatórios do snapshot.
- **Nenhum id duplicado** no snapshot.

## SAR (ANA)

- **Status:** ainda não testado.

## Chuva por região/sub-bacia

- **Status:** ainda não testado.

## Decisão final

- Pendente até testar SAR e a fonte de chuva.
