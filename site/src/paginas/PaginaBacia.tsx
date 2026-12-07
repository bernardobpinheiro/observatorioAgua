import { useParams, Link } from "react-router-dom";
import { usarDados } from "../usarDados";
import type { Bacias, SituacaoAtual } from "../tipos";
import { faixaDoAcude } from "../faixas";
import { formatarData, formatarNumero } from "../util";
import AvisoAtrasado from "../componentes/AvisoAtrasado";

export default function PaginaBacia() {
  const { nome } = useParams<{ nome: string }>();
  const estadoBacias = usarDados<Bacias>("/dados/bacias.json");
  const estadoAcudes = usarDados<SituacaoAtual>("/dados/situacao-atual.json");

  if (estadoBacias.status === "carregando" || estadoAcudes.status === "carregando")
    return <p className="carregando">Carregando…</p>;
  if (estadoBacias.status === "erro") return <p className="erro">{estadoBacias.erro}</p>;
  if (estadoAcudes.status === "erro") return <p className="erro">{estadoAcudes.erro}</p>;

  const bacia = estadoBacias.dados.bacias.find((b) => b.bacia === nome);
  if (!bacia) return <p className="erro">Bacia "{nome}" não encontrada.</p>;

  const acudesDaBacia = estadoAcudes.dados.acudes.filter((a) => a.bacia === nome);
  const dataMaisRecente = acudesDaBacia.reduce(
    (max, a) => (a.data > max ? a.data : max),
    acudesDaBacia[0]?.data ?? ""
  );

  return (
    <div>
      <h1>Bacia {bacia.bacia}</h1>
      {dataMaisRecente && <AvisoAtrasado data={dataMaisRecente} />}

      <p>
        <strong>{formatarNumero(bacia.volume_perc)}%</strong> da capacidade — {formatarNumero(bacia.volume_total_hm3)}{" "}
        de {formatarNumero(bacia.capacidade_total_hm3)} hm³, em {bacia.num_acudes} açudes
      </p>

      {/* TODO: ritmo de perda de água (série histórica agregada da bacia) —
          Fase 6 vai precisar de uma série por bacia, ainda não gerada. */}

      <h2>Açudes da bacia</h2>
      <table className="tabela-serie">
        <thead>
          <tr>
            <th>Açude</th>
            <th>Município</th>
            <th>Data</th>
            <th>Volume (%)</th>
          </tr>
        </thead>
        <tbody>
          {acudesDaBacia
            .sort((a, b) => a.volume_perc - b.volume_perc)
            .map((a) => {
              const faixa = faixaDoAcude(a.volume_perc, a.acima_capacidade);
              return (
                <tr key={a.id}>
                  <td>
                    <Link to={`/acude/${a.id}`}>{a.nome}</Link>
                  </td>
                  <td>{a.municipio}</td>
                  <td>{formatarData(a.data)}</td>
                  <td style={{ color: faixa.cor, fontWeight: "bold" }}>
                    {formatarNumero(a.volume_perc)}%
                  </td>
                </tr>
              );
            })}
        </tbody>
      </table>
    </div>
  );
}
