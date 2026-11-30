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

- **Lacuna em 2026-10-30**: ausente nas três séries testadas ao mesmo tempo (Castanhão, Orós, Tijuquinha). **Atualização (Fase 3, com os 144 açudes):** não é uma lacuna de todo o portal como suspeitado — só 4 dos 144 açudes faltam nessa data. O padrão de falha realmente sistêmica (dezenas de açudes faltando no mesmo dia) aparece em outro período: dezembro de 2003 tem dias com até 59 dos 144 açudes faltando ao mesmo tempo, consistente com uma indisponibilidade real do portal/fonte naquela época, não um problema de um açude isolado.
- **`volume` com baixa resolução em açudes pequenos**: no Tijuquinha (capacidade 0,5 hm³), o campo `volume` fica igual por vários dias por arredondamento de 2 casas decimais, enquanto `nivel` muda suavemente. Não é sensor travado — é falta de precisão do campo. Preferir `nivel` ou `volume_perc` para detectar mudança real em açudes pequenos.
- **`volume > capacidade` é esperado quando `sangrando: true`** (ex.: açude Caldeirões, capacidade 1,24 hm³, volume 1,28 hm³). A regra de plausibilidade da Fase 3 precisa tolerar isso, não marcar como erro.
- **Nenhum nulo** em campos-chave (`capacidade`, `latitude`, `longitude`, `nome`) nos 144 reservatórios do snapshot.
- **Nenhum id duplicado** no snapshot.

## SAR (ANA)

- **Status:** testado em 2026-11-03, aprovado com ressalvas importantes.
- **URL:** https://www.ana.gov.br/sar/nordeste-e-semiarido/ceara
- **Formato:** CSV exportado manualmente (`;` como separador, vírgula decimal, datas `dd/mm/yyyy`). Ainda falta achar o endpoint JSON/XHR real por trás da página (como fizemos com o Portal Hidrológico) para poder automatizar na Fase 2.
- **Amostra salva:** `data/samples/ana-reservatorios-2026-11-03.csv` (155 reservatórios do Ceará + 1 linha `TOTAL`).

### Achados da validação

- **Não é um snapshot único:** cada reservatório tem sua própria `Data de Referência` — a maioria é 29/10/2026 (114 linhas), mas algumas vão até 23/10/2026 (11 dias "velhas" em relação à data da exportação) e outras são 02/11 ou 03/11. Diferente do Portal Hidrológico, que dá o mesmo dia pra todos.
- **Valores especiais em vez de número:** 45 reservatórios com `S/INF` (sem informação), 6 com `Seco`, 8 com `Cheio` nas colunas Cota/Volume/Volume(%) — qualquer parser precisa tratar essas strings antes de converter pra número.
- **8 reservatórios sem bacia** (campo `-`).
- **Soma de capacidade bate exatamente** com a linha TOTAL (18.848,60 hm³). A soma de volume não bate sozinha (7.986,13 calculado vs 8.029,74 no TOTAL) porque o cálculo do TOTAL aparentemente trata `Cheio` como volume = capacidade e/ou `Seco` como 0 — precisa confirmar essa regra antes de reproduzir o total.
- **Cobertura:** 155 reservatórios no ANA vs 144 no Portal Hidrológico. Comparando os nomes, pelo menos 19 só aparecem no ANA (ex.: Ayres de Sousa, Umari, Pirabibu) — pode ser cobertura real diferente ou só diferença de grafia; não confirmado ainda.

### Comparação direta Portal × ANA (mesma data, 2026-10-29)

| Açude | Campo | Portal Hidrológico | ANA | Igual? |
|---|---|---|---|---|
| Castanhão | capacidade (hm³) | 6700,00 | 6.700,00 | ✅ |
| Castanhão | nível / volume / % | 89,64 / 1869,77 / 27,91% | 89,64 / 1.869,77 / 27,91% | ✅ exato |
| Orós | capacidade (hm³) | **1752,36** | **1.940,00** | ❌ diferem 10,7% |
| Orós | nível / volume | 198,23 / 1522,50 | 198,23 / 1.522,50 | ✅ exato |
| Orós | volume % | 86,88% | 78,48% | ❌ (decorre só da capacidade diferente) |
| Tijuquinha | capacidade (hm³) | **0,50** | **0,97** | ❌ quase o dobro |
| Tijuquinha | nível / volume | 351,34 / 0,41 | 351,34 / 0,41 | ✅ exato |
| Tijuquinha | volume % | 82,31% | 42,27% | ❌ (decorre só da capacidade diferente) |

**Conclusão da comparação:** as medições brutas (nível, volume em hm³) são **idênticas** entre as duas fontes nas três amostras — ambas parecem puxar do mesmo monitoramento de base. A diferença real está na **capacidade cadastrada** de cada açude, que o Portal e o ANA registram de forma diferente para Orós e Tijuquinha (não para Castanhão). Isso é coerente com o fato conhecido de que a capacidade nominal de açudes pode ser revisada ao longo do tempo (ex.: Orós teve estudo de batimetria que reduziu a capacidade efetiva por assoreamento) — uma fonte pode estar com o valor de projeto antigo e a outra com o valor revisado.

**Implicação prática:** o campo "volume %" de qualquer fonte só é confiável se a gente souber qual capacidade foi usada para calculá-lo. Para o Observatório, faz mais sentido manter uma **tabela própria de capacidade por açude** e calcular o percentual nós mesmos a partir do volume em hm³, em vez de confiar no campo "%" de qualquer uma das duas fontes diretamente.

### Por que a capacidade diverge (confirmado por reportagem, não é só suspeita)

Pesquisa (2026-11-03) confirmou que essa divergência é um caso conhecido, não um erro de uma das fontes:

- A Cogerh (que roda o Portal Hidrológico) recalculou a capacidade de alguns açudes a partir de estudos de **batimetria** (medição do fundo do reservatório), que leva em conta o assoreamento (acúmulo de sedimento) ao longo dos anos.
- O **Dnocs** (órgão federal que historicamente projetou essas barragens) continua usando a **capacidade de projeto original**, sem ajuste por assoreamento. O SAR/ANA aparenta herdar esses valores mais antigos/de projeto.
- Caso documentado: na sangria do Orós em 2026, "o Portal Hidrológico da Cogerh informa que o Açude Orós está com 88,93% da capacidade total, enquanto o Dnocs aponta que o reservatório já atingiu 99,58% do volume" (mesma água, dois percentuais, porque cada um usa uma capacidade de referência diferente). [Fonte: Diário do Nordeste](https://diariodonordeste.verdesmares.com.br/ceara/oros-vai-sangrar-cogerh-se-reune-com-dnocs-para-definir-real-volume-do-2-maior-acude-do-ce-1.3757251)
- Para o Tijuquinha, reportagens de 2023–2026 citam capacidade de 0,48 hm³ (perto do valor do Portal: 0,50), enquanto reportagens de 2017–2019 citam ~0,88 hm³ (perto do valor do ANA: 0,97) — mesmo padrão: Portal com o valor revisado/recente, ANA com o valor antigo.

**Decisão:** usar o **Portal Hidrológico (Cogerh/Funceme) como fonte de capacidade de referência**, por refletir o estudo de batimetria mais recente. O ANA/SAR fica como fonte de checagem para nível e volume (que bateram exatamente), não para capacidade.

## Chuva por região/sub-bacia (Funceme)

- **Status:** testado em 2026-11-03, aprovado com uma ressalva importante sobre dados recentes.
- **Base URL:** `https://api1.funceme.br/rpc/v1/calendario`
- **Tipo:** API JSON **não documentada publicamente** — encontrada por inspeção do JavaScript/Network do site da Funceme, igual ao Portal Hidrológico. Pode mudar sem aviso, não é um contrato estável.
- **Não usamos nenhuma credencial encontrada no JavaScript do site** — todas as consultas abaixo funcionam com uma requisição GET simples, sem header especial e sem autenticação.

### Parâmetros e endpoints testados

`GET /rpc/v1/calendario?produto={regioes|sub-bacias}&periodo={dia|mes}&metrica=media&ano=AAAA&mes=M[&dia=D]`

- `produto=regioes`: 12 regiões hidrográficas.
- `produto=sub-bacias`: 39 sub-bacias.
- `periodo=dia` (com `dia=D`): chuva do dia. `normal` e `desvio` sempre vêm como `0` (não calculados nessa granularidade); tem o campo `npostos` (quantidade de postos pluviométricos usados na média Thiessen daquele dia).
- `periodo=mes` (sem `dia`): chuva acumulada do mês, com `normal` e `desvio` preenchidos de verdade. **Correção (Fase 3, ao baixar o histórico completo):** isso só vale para `produto=regioes` — todos os meses de `produto=sub-bacias` baixados (2002-2026) vieram **com** `npostos`. A validação original da Fase 1 só tinha testado `regioes` no modo mensal.
- `metrica=media` corresponde à média Thiessen (confirmado no código-fonte do site pelo usuário).
- Resposta sempre no formato `{"meta": {}, "data": {"data_processamento": "...", "list": [{"id", "nome", "min", "max", "observado", "normal", "desvio", "npostos"?}]}}`.

### Amostras salvas

| Arquivo | Consulta |
|---|---|
| `data/samples/funceme-chuva-regioes-dia-2026-04-15.json` | regiões, dia, 15/04/2026 |
| `data/samples/funceme-chuva-subbacias-dia-2026-04-15.json` | sub-bacias, dia, 15/04/2026 |
| `data/samples/funceme-chuva-regioes-mes-2026-04.json` | regiões, mês, 04/2026 (com normal/desvio) |
| `data/samples/funceme-chuva-regioes-dia-2026-11-03-preliminar.json` | regiões, dia, **hoje** — exemplo de dado preliminar (ver ressalva abaixo) |

### Validação

- ✅ Testado via `curl` **e** via Python (`urllib`, biblioteca padrão) fora do navegador, sem nenhum header especial — confirma que dá pra automatizar na Fase 4 sem precisar simular browser.
- ✅ Contagens batem com o que foi observado manualmente: 12 regiões, 39 sub-bacias.
- ✅ Sem nulos em `id`/`nome`/`observado`, sem ids duplicados, nas amostras testadas.
- ✅ Histórico disponível pelo menos desde 2002 (testado 2002, 2015, 2026 no mesmo dia 15/04) — útil pra Fase 2/6, que precisam de anos secos e chuvosos antigos.
- ⚠️ **Dado do dia atual é preliminar e fica incompleto por um tempo.** Comparando o dia 15/04/2026 (já consolidado, `npostos` de 27 a 78 por região) com o dia de hoje (03/11/2026, mesmo dia da consulta: `npostos` de 1 a 11 por região, `observado=0` quase em toda região) — isso não significa "não choveu", significa que poucos postos pluviométricos já reportaram. **Regra para o pipeline:** nunca tratar os dados de hoje/ontem como definitivos; re-buscar datas recentes por alguns dias até `npostos` estabilizar, antes de considerar o valor final.
- ℹ️ `min`/`max` parecem ser extremos históricos para aquele dia/mês do calendário (variam entre anos e entre dia/mês), não limites de validação fixos — tratar como informativo, não como regra de plausibilidade por enquanto.

### Coleta histórica (fica para a Fase 2, não feita agora)

Conforme pedido: a coleta em massa do histórico (todas as datas, todas regiões/sub-bacias) deve ter cache local, pausa entre requisições e retomada em caso de falha — isso é trabalho da Fase 2 (coletor com repetição), não desta validação.

## Decisão final

- **Fonte principal do histórico e coleta diária:** Portal Hidrológico — snapshot único por dia, cobre 144 açudes, schema limpo, sem valores especiais em string, e usa capacidade revisada por batimetria.
- **Fonte de capacidade de referência:** Portal Hidrológico (ver seção acima — o Dnocs/ANA usa capacidade de projeto antiga, sem ajuste por assoreamento).
- **Fonte de checagem:** SAR/ANA (https://www.ana.gov.br/sar/nordeste-e-semiarido/ceara) — útil para checar nível e volume (bateram exatamente nas 3 amostras), não para capacidade. Exige tratamento de datas por reservatório e de valores especiais (`S/INF`/`Seco`/`Cheio`).
- **Fonte de chuva:** API da Funceme (`api1.funceme.br/rpc/v1/calendario`) — regiões e sub-bacias, diário e mensal, histórico desde pelo menos 2002. Regra obrigatória: tratar o(s) último(s) dia(s) como preliminar até `npostos` estabilizar.
- **Pendente:** achar o endpoint JSON real por trás da exportação do ANA (hoje é exportação manual em CSV) — não bloqueia o resto da Fase 1.
