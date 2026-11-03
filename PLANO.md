# Plano de implementação: Observatório Hídrico do Ceará

**Objetivo:** mostrar quais bacias do Ceará estão perdendo água mais rápido e estimar por quanto tempo a água deve durar.

**Primeira versão:** 3 a 4 semanas, com 10 a 15 horas por semana (estimativa).

**Regra principal:** o portal oficial continua sendo a referência. O projeto analisa os dados, mas não substitui as informações oficiais.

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
- [ ] Mover a etapa "Checar regras dos açudes" para antes de "Resumir o resultado" na skill
- [ ] Criar o repositório no GitHub e enviar o primeiro commit

## Fase 1: Validar as fontes (2 a 4 h)

**Decisão a tomar:** escolher a fonte principal do histórico, a fonte da coleta diária e a fonte de checagem.

- [ ] Baixar dados de Castanhão, Orós e um açude pequeno no Portal Hidrológico
- [ ] Testar a consulta dos mesmos açudes no SAR, da ANA
- [ ] Testar a fonte de chuva por região ou sub-bacia
- [ ] Salvar amostras em `data/samples/`, com fonte, URL e data da coleta
- [ ] Comparar portal e ANA nos mesmos dias
- [ ] Anotar limites de uso, lacunas e diferenças de unidade
- [ ] Registrar as decisões em `docs/fontes.md`
- [ ] Escrever o `SPEC.md`

**Pronto quando:** as três fontes estiverem definidas ou houver um plano B documentado.

## Fase 2: Montar o histórico (4 a 6 h)

- [ ] Montar a lista dos 144 açudes com código, nome, município, bacia, capacidade e coordenadas
- [ ] Criar o coletor do histórico, com repetição em caso de falha
- [ ] Baixar dez anos de dados em blocos menores
- [ ] Guardar os arquivos originais sem alteração
- [ ] Registrar sucesso, falha e quantidade de linhas de cada coleta
- [ ] Criar testes com as amostras salvas

**Pronto quando:** rodar a coleta duas vezes não duplicar dados.

## Fase 3: Modelar e validar os dados (6 a 8 h)

- [ ] Criar as migrações do PostgreSQL
- [ ] Criar as tabelas `acude`, `medicao`, `chuva_regiao` e `execucao_coleta`
- [ ] Carregar os dados com chave única por açude e data
- [ ] Detectar lacunas, duplicados e sequências de valores repetidos
- [ ] Detectar volumes acima da capacidade e mudanças bruscas
- [ ] Definir o conjunto fixo de açudes usado nas comparações anuais
- [ ] Calcular o percentual por bacia com soma de volumes e capacidades

**Pronto quando:** existir um relatório de qualidade e os totais conferirem com uma amostra oficial.

## Fase 4: Automatizar a coleta (3 a 4 h)

- [ ] Criar a coleta diária no GitHub Actions
- [ ] Rodar testes em cada pull request
- [ ] Guardar segredos no GitHub, nunca no código
- [ ] Criar alerta para coleta com falha ou dados atrasados
- [ ] Documentar como recuperar uma coleta com falha

**Pronto quando:** a coleta rodar sozinha por sete dias seguidos.

## Fase 5: API e site (8 a 10 h)

- [ ] Criar endpoints para açudes, histórico, bacias e situação atual
- [ ] Mostrar fonte e data da última atualização nas respostas
- [ ] Criar o mapa com as faixas oficiais de volume
- [ ] Criar a página do açude, com histórico e comparação entre anos
- [ ] Criar a página da bacia, com ritmo de perda de água
- [ ] Tratar carregamento, falta de dados e dados atrasados
- [ ] Testar no celular e rodar `/verify`

**Pronto quando:** uma pessoa conseguir responder pelo site como está um açude e sua bacia.

## Fase 6: Análise e projeção (6 a 8 h)

- [ ] Medir a perda de água por açude e bacia no período seco
- [ ] Comparar o ano atual com anos secos e chuvosos
- [ ] Criar uma regra simples como base de comparação
- [ ] Estimar os dias até 30% da capacidade
- [ ] Testar a projeção em anos anteriores, sem usar dados futuros
- [ ] Mostrar erro e margem de incerteza no site
- [ ] Mostrar a projeção apenas onde houver dados suficientes
- [ ] Explicar que evaporação, abastecimento e transferências também afetam o volume

**Pronto quando:** a projeção superar a regra simples ou o resultado negativo estiver documentado.

## Fase 7: Publicação e portfólio (3 a 4 h)

- [ ] Publicar banco, API e site
- [ ] Configurar monitoramento básico
- [ ] Escrever o README com link, arquitetura, decisões e limitações
- [ ] Citar Cogerh, Funceme e ANA, e explicar a frequência de atualização
- [ ] Pedir para três pessoas testarem e corrigir os principais problemas
- [ ] Escrever um artigo curto com os principais achados
- [ ] Adicionar o projeto ao currículo com números reais

**Pronto quando:** uma pessoa de fora conseguir entender e usar o projeto sem sua ajuda.

## O que implementar pessoalmente

Use o Claude Code para acelerar, mas escreva ou revise com atenção:

- As regras de qualidade dos dados
- O cálculo por bacia
- A projeção e a avaliação do erro
- As conclusões publicadas no site

## Fica para depois

- dbt
- Docker
- Alertas para usuários
- Outros estados
- Modelos mais complexos de previsão
