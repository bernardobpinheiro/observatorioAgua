import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { Link } from "react-router-dom";
import { caminhoDados, usarDados } from "../usarDados";
import type { Bacias, SituacaoAtual } from "../tipos";
import { faixaDoAcude, LEGENDA } from "../faixas";
import { formatarData, formatarNumero } from "../util";
import AvisoAtrasado from "../componentes/AvisoAtrasado";

const CENTRO_CEARA: [number, number] = [-5.2, -39.3];

export default function PaginaInicial() {
  const estado = usarDados<SituacaoAtual>(caminhoDados("situacao-atual.json"));
  const estadoBacias = usarDados<Bacias>(caminhoDados("bacias.json"));

  if (estado.status === "carregando") return <p className="carregando">Carregando açudes…</p>;
  if (estado.status === "erro")
    return <p className="erro">Não foi possível carregar os dados: {estado.erro}</p>;

  const { acudes, gerado_em } = estado.dados;
  const dataMaisRecente = acudes.reduce((max, a) => (a.data > max ? a.data : max), acudes[0].data);

  return (
    <div>
      <AvisoAtrasado data={dataMaisRecente} />
      <p className="metadados">
        {acudes.length} açudes monitorados · gerado em {formatarData(gerado_em.slice(0, 10))}
      </p>

      <MapContainer center={CENTRO_CEARA} zoom={7} style={{ height: "70vh", width: "100%" }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {acudes.map((a) => {
          const faixa = faixaDoAcude(a.volume_perc, a.acima_capacidade);
          return (
            <CircleMarker
              key={a.id}
              center={[a.latitude, a.longitude]}
              radius={6}
              pathOptions={{ color: faixa.cor, fillColor: faixa.cor, fillOpacity: 0.85 }}
            >
              <Popup>
                <strong>{a.nome}</strong> ({a.municipio})
                <br />
                {formatarNumero(a.volume_perc)}% — {faixa.rotulo}
                <br />
                {formatarNumero(a.volume_hm3)} / {formatarNumero(a.capacidade_hm3)} hm³
                <br />
                <Link to={`/acude/${a.id}`}>ver histórico</Link>
              </Popup>
            </CircleMarker>
          );
        })}
      </MapContainer>

      <ul className="legenda">
        {LEGENDA.map((f) => (
          <li key={f.rotulo}>
            <span className="cor-legenda" style={{ backgroundColor: f.cor }} />
            {f.rotulo}
          </li>
        ))}
      </ul>

      <h2>Bacias hidrográficas</h2>
      {estadoBacias.status === "ok" && (
        <table className="tabela-serie">
          <thead>
            <tr>
              <th>Bacia</th>
              <th>Açudes</th>
              <th>Volume (%)</th>
            </tr>
          </thead>
          <tbody>
            {[...estadoBacias.dados.bacias]
              .sort((a, b) => a.volume_perc - b.volume_perc)
              .map((b) => {
                const faixa = faixaDoAcude(b.volume_perc, false);
                return (
                  <tr key={b.bacia}>
                    <td>
                      <Link to={`/bacia/${encodeURIComponent(b.bacia)}`}>{b.bacia}</Link>
                    </td>
                    <td>{b.num_acudes}</td>
                    <td style={{ color: faixa.cor, fontWeight: "bold" }}>
                      {formatarNumero(b.volume_perc)}%
                    </td>
                  </tr>
                );
              })}
          </tbody>
        </table>
      )}
    </div>
  );
}
