---
name: validar-fonte-dados
description: Valida o schema e o formato de uma fonte de dados (CSV, JSON ou resposta de API) antes de ela ser usada no projeto. Use quando importar, atualizar ou receber um novo arquivo/endpoint de dados de qualidade da água, vazão, chuva ou qualquer outra fonte, para checar colunas esperadas, tipos, campos obrigatórios e valores ausentes.
---

# Validar fonte de dados

Checklist para validar um arquivo (CSV/JSON) ou resposta de API antes de integrá-lo ao Observatório da Água.

## Passos

1. **Carregar a amostra**
   - Ler o arquivo ou chamar o endpoint e obter uma amostra representativa (cabeçalho + algumas linhas, ou o payload JSON completo se for pequeno).

2. **Checar estrutura (schema)**
   - Listar as colunas/campos presentes e comparar com as colunas/campos esperados para esse tipo de fonte (se já houver um schema de referência no projeto, usá-lo; caso contrário, perguntar ao usuário quais campos são obrigatórios antes de prosseguir).
   - Reportar colunas faltantes, colunas extras inesperadas e diferenças de nomenclatura (ex.: `data_coleta` vs `data`).

3. **Checar tipos de dados**
   - Para cada coluna esperada, verificar se o tipo é consistente em toda a amostra (datas como data, números como número, etc.).
   - Reportar linhas onde o tipo não corresponde ao esperado (ex.: texto em coluna numérica).

4. **Checar campos obrigatórios e valores ausentes**
   - Para os campos marcados como obrigatórios, calcular a taxa de nulos/vazios.
   - Reportar qualquer campo obrigatório com valores ausentes, com contagem e exemplos de linhas afetadas.

5. **Checar duplicidade e plausibilidade básica**
   - Verificar linhas duplicadas (mesma chave, ex.: estação + data).
   - Verificar valores fora de faixa plausível quando houver uma faixa conhecida (ex.: pH entre 0 e 14, percentuais entre 0 e 100).

6. **Resumir o resultado**
   - Apresentar um resumo objetivo: fonte aprovada, aprovada com ressalvas, ou reprovada — com a lista de problemas encontrados, cada um com exemplo concreto (linha/campo/valor).
   - Não prosseguir com a integração da fonte se houver falhas críticas (campos obrigatórios ausentes ou schema incompatível) sem confirmar com o usuário.

7. **Checar regras dos açudes**
   - Comparar uma amostra entre Portal Hidrológico e ANA.
   - Verificar sequências de valores repetidos e lacunas de datas.
   - Verificar se o volume ultrapassa a capacidade do açude.
   - Registrar fonte, URL, data da coleta e unidades.
   - Guardar a amostra original para usar nos testes.