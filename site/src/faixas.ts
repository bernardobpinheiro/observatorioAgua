// Faixas oficiais de "Volume Armazenado (%)" do Portal Hidrológico
// (ver docs/esquema.md). Cores escolhidas e validadas contra daltonismo
// com a skill dataviz — só as 4 faixas do meio passam o validador
// sozinhas; "muito crítica" (cinza) e "vertendo" são exceções
// documentadas, sempre mostradas com rótulo de texto, nunca só a cor.

export interface Faixa {
  rotulo: string;
  cor: string;
}

const FAIXAS: { max: number; faixa: Faixa }[] = [
  { max: 10, faixa: { rotulo: "muito crítica", cor: "#6b6b68" } },
  { max: 30, faixa: { rotulo: "crítica", cor: "#e34948" } },
  { max: 50, faixa: { rotulo: "alerta", cor: "#eda100" } },
  { max: 70, faixa: { rotulo: "confortável", cor: "#008300" } },
  { max: Infinity, faixa: { rotulo: "muito confortável", cor: "#2a78d6" } },
];

const VERTENDO: Faixa = { rotulo: "vertendo", cor: "#6250d6" };

export function faixaDoAcude(volumePerc: number, acimaCapacidade: boolean): Faixa {
  if (acimaCapacidade) return VERTENDO;
  return FAIXAS.find((f) => volumePerc <= f.max)!.faixa;
}

export const LEGENDA: Faixa[] = [...FAIXAS.map((f) => f.faixa), VERTENDO];
