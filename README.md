# Observatório Hídrico do Ceará

Mostra quais bacias do Ceará estão perdendo água mais rápido e estima
por quanto tempo a água deve durar, a partir de dados públicos de
nível/volume de 144 açudes e chuva por região hidrográfica.

**[bernardobpinheiro.github.io/observatorioAgua](https://bernardobpinheiro.github.io/observatorioAgua/)**

![Mapa dos 144 açudes monitorados, coloridos pela faixa oficial de volume](docs/imagens/mapa.png)

**O portal oficial continua sendo a referência.** Este projeto analisa
dados públicos; não substitui as informações da Cogerh.

## O que o site mostra

- Um mapa dos 144 açudes monitorados, coloridos pelas faixas oficiais
  de "Volume Armazenado (%)" publicadas no Portal Hidrológico.
- Histórico de cada açude, com comparação entre os últimos anos.
- Situação agregada por bacia hidrográfica e o ritmo de perda de água
  no período seco.
- Uma projeção simples de dias até 30% da capacidade, testada contra o
  que realmente aconteceu em 713 casos históricos antes de virar
  padrão (ver `docs/projecao.md`).

## Arquitetura

```text
GitHub Actions roda 1 vez por dia (23h BRT)
→ baixa e valida os dados
→ atualiza os arquivos Parquet
→ gera os JSONs estáticos do site
→ publica no GitHub Pages
```

Sem servidor, sem banco de dados sempre ligado, sem custo de
infraestrutura:

- **Coleta:** Python puro (`urllib`), sem dependência de nenhuma SDK —
  os três endpoints (Portal Hidrológico, Funceme, ANA) são APIs
  públicas não documentadas, encontradas por inspeção manual.
- **Armazenamento:** arquivos Parquet versionados no próprio
  repositório Git — ele é o banco de dados.
- **Consultas e análise:** DuckDB, direto sobre os Parquet.
- **Site:** React + Vite, lendo JSONs estáticos gerados pelo pipeline
  (nenhuma chamada de API acontece no navegador de quem acessa).
- **Publicação:** GitHub Pages, via GitHub Actions.

### Por que uma arquitetura estática foi suficiente

Os dados mudam no máximo uma vez por dia (a própria fonte não publica
com mais frequência que isso) e o volume é pequeno o bastante (um
repositório de algumas centenas de MB, no total) para caber
inteiramente versionado em Git sem precisar de um banco de dados
externo. Um site que lê JSON estático, atualizado 1x por dia por um
job agendado, responde exatamente ao mesmo problema que um backend
sempre ligado resolveria aqui — com menos peças para manter e custo
zero de hospedagem.

## Fontes de dados

| Fonte | Papel | Frequência de atualização |
|---|---|---|
| [Portal Hidrológico](https://www.hidro.ce.gov.br) (Cogerh/Funceme) | Principal — nível, volume e capacidade dos 144 açudes | Diária (coleta própria às 23h BRT) |
| [Funceme](https://www.funceme.br) | Chuva por região hidrográfica e sub-bacia | Diária |
| [SAR/ANA](https://www.ana.gov.br/sar/nordeste-e-semiarido/ceara) | Checagem cruzada de nível/volume (não de capacidade) | Usada só na validação (Fase 1), não na coleta diária |

Por que o Portal Hidrológico é a fonte principal, e não a ANA/SAR —
incluindo o caso documentado da divergência de capacidade do Orós e do
Tijuquinha entre as duas fontes — está em `docs/fontes.md`.

## Decisões e limitações conhecidas

- **Nenhuma das três fontes tem API pública documentada** — os
  endpoints foram encontrados por inspeção manual e podem mudar sem
  aviso. A coleta diária falha de forma visível (abre uma Issue
  automática) quando isso acontece, em vez de falhar em silêncio.
- **A chuva da Funceme é tratada como melhor esforço**, não essencial:
  um dia em que a API da Funceme está instável não impede a coleta dos
  144 açudes de ser commitada — só fica registrado um aviso no log.
  Ver `docs/operacao.md`.
- **O percentual de volume é sempre calculado por nós** (volume ÷
  capacidade de referência do Portal Hidrológico), nunca copiado do
  campo "%" de nenhuma fonte — porque a capacidade cadastrada de um
  açude pode ser revisada ao longo do tempo, e isso evita misturar
  percentuais calculados com denominadores diferentes na mesma série.
- **A projeção é simples de propósito**: regressão linear numa janela
  de 30 dias, escolhida por backteste contra 713 casos reais, não por
  suposição. Ela não modela evaporação, abastecimento humano nem
  transferências entre açudes — só extrapola a tendência recente de
  volume. Ver `docs/projecao.md` para os números do teste.
- **Checagens de qualidade são automáticas, mas não corrigem o dado**:
  lacunas, duplicados, sequências de valor repetido e mudanças bruscas
  são detectados e documentados (`docs/qualidade.md`), não removidos —
  o objetivo é saber onde confiar menos, não esconder problemas.

## Rodando localmente

```bash
pip install -r requirements.txt
python3 scripts/processar_dados.py      # data/raw/ -> data/processed/
python3 scripts/gerar_json_site.py      # data/processed/ -> site/public/dados/
cd site && npm install && npm run dev
```

Testes: `python3 -m unittest discover -s tests`.

## Documentação completa

- `PLANO.md` — plano de implementação, fase a fase.
- `SPEC.md` — especificação funcional.
- `docs/fontes.md` — validação das três fontes de dados.
- `docs/esquema.md` — esquema dos dados processados.
- `docs/qualidade.md` — relatório de qualidade dos dados.
- `docs/operacao.md` — operação da coleta diária, recuperação de falhas.
- `docs/projecao.md` — backteste da projeção de dias até 30%.
