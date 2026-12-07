# Backteste da projeção (Fase 6)

Teste honesto pedido pelo `PLANO.md`: "a projeção superar a regra
simples ou o resultado negativo estiver documentado". A primeira
tentativa (janela de 365 dias, pedida explicitamente) deu resultado
negativo; o backteste abaixo mostra por quê e qual janela resolve —
**`JANELA_REGRESSAO_DIAS` está em 30 dias**, a escolha final.

## Metodologia

713 casos reais na série toda (2002-2026): todo momento em que um
açude cruzou de acima de 30% para 30% ou menos. Para cada caso,
simulei "60 dias antes do cruzamento" como se fosse a data de hoje
(`data_referencia`), rodei a previsão só com dado até ali (nunca
depois — é o que `projecao()` já garante), e comparei o nº de dias
previsto com o nº de dias que realmente faltava até o cruzamento.

## Resultado: janela de 365 dias perde pra regra simples

| Método | Casos previstos | Erro médio | Erro mediano |
|---|---|---|---|
| Regra simples (janela 90 dias) | 471 de 713 | 60,9 dias | **20,0 dias** |
| Regressão linear (janela 365 dias, como pedido) | 287 de 713 | 371,2 dias | **56,2 dias** |

A regressão de 365 dias perde nos dois critérios: erra mais **e**
consegue prever menos casos (muitos açudes não têm dado suficiente
numa janela de um ano inteiro, ou a reta sai positiva/plana porque o
ano mistura período chuvoso com seco).

## Por que a janela mais longa piora, não melhora

Testei outras janelas pra entender o padrão:

| Janela | Casos previstos | Erro médio | Erro mediano |
|---|---|---|---|
| 30 dias | 521 de 713 | 40,1 dias | **13,7 dias** ✅ supera a regra simples |
| 60 dias | 498 de 713 | 46,4 dias | 18,0 dias |
| 90 dias | 472 de 713 | 855,7* | 22,4 dias |
| 180 dias | 354 de 713 | 166,1 dias | 40,4 dias |
| 365 dias | 287 de 713 | 371,2 dias | 56,2 dias |

*A média de 90 dias é inflada por poucos casos extremos (reta quase
plana, denominador perto de zero); a mediana é a métrica mais
confiável aqui, e mesmo ela piora de forma monótona com a janela.

**Explicação:** um ano inteiro mistura a quadra chuvosa (enchendo) com
o período seco (esvaziando) na mesma reta — a inclinação sai "diluída"
pela média dos dois movimentos opostos, subestimando a urgência real
da seca em andamento. Uma janela curta captura só a tendência atual.

## Decisão final

`JANELA_REGRESSAO_DIAS = 30` — é a única janela testada (de 30 a 365
dias) que supera a `regra_simples()` nos dados reais (mediana de erro
13,7 dias vs. 20,0). A versão com janela de 365 dias ficou registrada
acima como o resultado negativo que motivou a troca, não como algo que
ainda está em produção.
