import { useParams } from "react-router-dom";
import { caminhoDados, usarDados } from "../usarDados";
import type { AcudeDetalhe, MedicaoDiaria } from "../tipos";
import { faixaDoAcude } from "../faixas";
import { diaDoAno, formatarData, formatarNumero, rotuloDiaDoAno } from "../util";
import AvisoAtrasado from "../componentes/AvisoAtrasado";
import GraficoLinha, { type SerieGrafico } from "../componentes/GraficoLinha";

// Claro -> escuro, mais antigo -> mais recente (rampa ordinal de um hue
// só, validada com a skill dataviz — ver docs/esquema.md).
const PALETA_ANOS = ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab"];

function montarSeriesPorAno(serie: MedicaoDiaria[]): SerieGrafico[] {
  const porAno = new Map<number, { x: number; y: number }[]>();
  for (const m of serie) {
    const ano = Number(m.data.slice(0, 4));
    const pontos = porAno.get(ano) ?? [];
    pontos.push({ x: diaDoAno(m.data), y: m.volume_perc });
    porAno.set(ano, pontos);
  }
  const ultimosAnos = [...porAno.keys()].sort((a, b) => a - b).slice(-4);
  return ultimosAnos.map((ano, i) => ({
    id: String(ano),
    rotulo: String(ano),
    cor: PALETA_ANOS[PALETA_ANOS.length - ultimosAnos.length + i],
    pontos: porAno.get(ano)!,
  }));
}

export default function PaginaAcude() {
  const { id } = useParams<{ id: string }>();
  const estado = usarDados<AcudeDetalhe>(caminhoDados(`acudes/${id}.json`));

  if (estado.status === "carregando") return <p className="carregando">Carregando…</p>;
  if (estado.status === "erro")
    return <p className="erro">Não foi possível carregar este açude: {estado.erro}</p>;

  const { acude, serie } = estado.dados;
  if (serie.length === 0) return <p className="erro">Sem medições para este açude.</p>;

  const ultima = serie[serie.length - 1];
  const faixa = faixaDoAcude(ultima.volume_perc, ultima.acima_capacidade);
  const recentes = serie.slice(-14).reverse();
  const seriesPorAno = montarSeriesPorAno(serie);

  return (
    <div>
      <h1>{acude.nome}</h1>
      <p className="metadados">
        {acude.municipio} · bacia {acude.bacia}
        {acude.ano_construcao ? ` · construído em ${acude.ano_construcao}` : ""}
      </p>

      <AvisoAtrasado data={ultima.data} />

      <p>
        <strong>{formatarNumero(ultima.volume_perc)}%</strong> ({faixa.rotulo}) em{" "}
        {formatarData(ultima.data)} — {formatarNumero(ultima.volume_hm3)} de{" "}
        {formatarNumero(acude.capacidade_hm3)} hm³
      </p>

      <h2>Comparação entre anos</h2>
      <GraficoLinha
        series={seriesPorAno}
        formatarX={rotuloDiaDoAno}
        formatarY={(y) => `${formatarNumero(y, 0)}%`}
        yMin={0}
        yMax={100}
      />

      <h2>Últimos 14 dias</h2>
      <table className="tabela-serie">
        <thead>
          <tr>
            <th>Data</th>
            <th>Nível (m)</th>
            <th>Volume (hm³)</th>
            <th>Volume (%)</th>
          </tr>
        </thead>
        <tbody>
          {recentes.map((m) => (
            <tr key={m.data}>
              <td>{formatarData(m.data)}</td>
              <td>{formatarNumero(m.nivel_m, 2)}</td>
              <td>{formatarNumero(m.volume_hm3)}</td>
              <td>{formatarNumero(m.volume_perc)}%</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
