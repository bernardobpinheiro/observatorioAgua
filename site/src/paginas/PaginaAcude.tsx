import { useParams } from "react-router-dom";
import { usarDados } from "../usarDados";
import type { AcudeDetalhe } from "../tipos";
import { faixaDoAcude } from "../faixas";
import { formatarData, formatarNumero } from "../util";
import AvisoAtrasado from "../componentes/AvisoAtrasado";

export default function PaginaAcude() {
  const { id } = useParams<{ id: string }>();
  const estado = usarDados<AcudeDetalhe>(`/dados/acudes/${id}.json`);

  if (estado.status === "carregando") return <p className="carregando">Carregando…</p>;
  if (estado.status === "erro")
    return <p className="erro">Não foi possível carregar este açude: {estado.erro}</p>;

  const { acude, serie } = estado.dados;
  if (serie.length === 0) return <p className="erro">Sem medições para este açude.</p>;

  const ultima = serie[serie.length - 1];
  const faixa = faixaDoAcude(ultima.volume_perc, ultima.acima_capacidade);
  const recentes = serie.slice(-14).reverse();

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

      {/* TODO: gráfico de histórico com comparação entre anos — próxima etapa,
          seguindo a skill dataviz (escolha de forma, marcas, interação). */}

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
