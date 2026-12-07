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
