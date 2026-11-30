# Operação da coleta diária (Fase 4)

## Como funciona

`.github/workflows/coleta-diaria.yml` roda todo dia às 23h BRT (02:00
UTC): coleta os últimos 10 dias de todos os açudes + o mês atual de
chuva, gera os Parquet, valida, e só commita se a validação passar
(`processamento/validar.py`). Nunca sobrescreve um dado bom com um dado
ruim — se a validação falhar, o commit simplesmente não acontece e
`data/` fica como estava.

`.github/workflows/testes.yml` roda a suíte de testes em toda PR e em
todo push na `main`.

## Segredos

**Nenhum segredo é necessário hoje.** As três fontes (Portal
Hidrológico, Funceme, ANA) são endpoints públicos sem autenticação —
ver `docs/fontes.md`. A única credencial usada é o `GITHUB_TOKEN`, que
o próprio GitHub Actions injeta automaticamente (usado pra commitar e
pra abrir Issues) — nunca aparece no código.

Se algum dia uma fonte passar a exigir chave de API, ela vai em
*Settings → Secrets and variables → Actions* do repositório, nunca em
um arquivo versionado.

## Quando a coleta falha

1. O workflow abre uma Issue automaticamente (label `coleta-falhou`),
   com link direto pro log da execução.
2. Veja o log: a causa mais provável é uma mudança no formato de
   resposta de uma das APIs não documentadas (risco já previsto desde
   a Fase 1, em `SPEC.md`) ou uma queda temporária da fonte.
3. **Para recuperar manualmente:**
   ```bash
   git pull
   python3 scripts/coletar_diario.py
   python3 scripts/processar_dados.py
   python3 scripts/validar_coleta.py $(python3 scripts/contar_medicoes.py)
   # se passou:
   git add data/ && git commit -m "Coleta manual de recuperação" && git push
   ```
4. Ou simplesmente dispare o workflow de novo manualmente: aba
   *Actions → Coleta diária → Run workflow* (o cache em `data/raw/`
   evita re-baixar o que já deu certo antes da falha).

## Dados atrasados (sem ser uma falha do coletor)

Se a última medição disponível estiver há mais de 2 dias, o workflow
abre uma Issue separada (label `dados-atrasados`) mesmo que a coleta
em si não tenha dado erro — é um sinal de que a fonte pode estar fora
do ar ou atrasada em publicar, não que o nosso código quebrou.

## Os 60 dias de inatividade

O GitHub desativa workflows agendados (`schedule`) depois de 60 dias
sem nenhum commit no repositório. Como a própria coleta diária commita
todo dia (quando há dado novo), isso nunca deveria acontecer em uso
normal — mas se o repositório ficar 60+ dias sem rodar com sucesso
(ex.: coleta falhando repetidamente sem ninguém notar), o agendamento
é desativado silenciosamente e precisa ser reativado manualmente na
aba *Actions*.
