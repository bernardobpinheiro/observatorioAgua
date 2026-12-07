// Mesmo limiar de "dados atrasados" decidido na Fase 4 (coleta diária):
// 2+ dias sem atualização.
const LIMITE_DIAS_ATRASADO = 2;

export function estaAtrasado(dataISO: string): boolean {
  const data = new Date(dataISO + "T00:00:00");
  const hoje = new Date();
  const dias = (hoje.getTime() - data.getTime()) / (1000 * 60 * 60 * 24);
  return dias > LIMITE_DIAS_ATRASADO;
}

export function formatarData(dataISO: string): string {
  const [ano, mes, dia] = dataISO.split("-");
  return `${dia}/${mes}/${ano}`;
}

export function formatarNumero(valor: number, casas = 1): string {
  return valor.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
}

export function diaDoAno(dataISO: string): number {
  const data = new Date(dataISO + "T00:00:00");
  const inicioAno = new Date(data.getFullYear(), 0, 1);
  return Math.round((data.getTime() - inicioAno.getTime()) / 86400000) + 1;
}

// Ano de referência só pra converter dia-do-ano de volta em "dd mmm" —
// o ano em si não aparece, 2027 não é bissexto então dia 366 (29/fev de
// anos bissextos) cai em 1/jan do ano seguinte nesse rótulo. É uma
// pequena aproximação aceita pra não complicar o eixo com anos bissextos.
export function rotuloDiaDoAno(dia: number): string {
  const data = new Date(2027, 0, 1);
  data.setDate(dia);
  return data.toLocaleDateString("pt-BR", { day: "2-digit", month: "short" });
}

// UTC nos dois lados (parse e formatação) de propósito — senão o fuso
// horário de quem acessa o site poderia deslocar a data em 1 dia.
export function diasDesdeEpoch(dataISO: string): number {
  return Math.round(Date.parse(dataISO + "T00:00:00Z") / 86400000);
}

export function rotuloDiasDesdeEpoch(dias: number): string {
  return new Date(dias * 86400000).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}
