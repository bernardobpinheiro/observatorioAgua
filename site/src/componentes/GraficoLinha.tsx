import { useMemo, useRef, useState } from "react";

export interface PontoSerie {
  x: number;
  y: number;
}

export interface SerieGrafico {
  id: string;
  rotulo: string;
  cor: string;
  pontos: PontoSerie[];
}

interface Props {
  series: SerieGrafico[];
  formatarX: (x: number) => string;
  formatarY: (y: number) => string;
  yMin?: number;
  yMax?: number;
  altura?: number;
}

const MARGEM = { topo: 12, baixo: 24, esquerda: 44, direita: 12 };

// Encontra o ponto da série com x mais próximo de um x-alvo (busca
// binária — as séries vêm ordenadas por x).
function pontoMaisProximo(pontos: PontoSerie[], xAlvo: number): PontoSerie | undefined {
  if (pontos.length === 0) return undefined;
  let ini = 0;
  let fim = pontos.length - 1;
  while (ini < fim) {
    const meio = (ini + fim) >> 1;
    if (pontos[meio].x < xAlvo) ini = meio + 1;
    else fim = meio;
  }
  if (ini > 0 && Math.abs(pontos[ini - 1].x - xAlvo) < Math.abs(pontos[ini].x - xAlvo)) {
    return pontos[ini - 1];
  }
  return pontos[ini];
}

export default function GraficoLinha({ series, formatarX, formatarY, yMin, yMax, altura = 280 }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [xApontado, setXApontado] = useState<number | null>(null);
  const largura = 720;

  const todosPontos = series.flatMap((s) => s.pontos);
  const xMinDados = Math.min(...todosPontos.map((p) => p.x));
  const xMaxDados = Math.max(...todosPontos.map((p) => p.x));
  const yMinDados = yMin ?? Math.min(0, ...todosPontos.map((p) => p.y));
  const yMaxDados = yMax ?? Math.max(...todosPontos.map((p) => p.y));

  const largInterna = largura - MARGEM.esquerda - MARGEM.direita;
  const altInterna = altura - MARGEM.topo - MARGEM.baixo;

  const escalaX = (x: number) =>
    MARGEM.esquerda + ((x - xMinDados) / (xMaxDados - xMinDados || 1)) * largInterna;
  const escalaY = (y: number) =>
    MARGEM.topo + altInterna - ((y - yMinDados) / (yMaxDados - yMinDados || 1)) * altInterna;
  const xDaEscala = (xPixel: number) =>
    xMinDados + ((xPixel - MARGEM.esquerda) / largInterna) * (xMaxDados - xMinDados);

  const caminhos = useMemo(
    () =>
      series.map((s) => ({
        ...s,
        d: s.pontos.map((p, i) => `${i === 0 ? "M" : "L"}${escalaX(p.x)},${escalaY(p.y)}`).join(" "),
      })),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [series, xMinDados, xMaxDados, yMinDados, yMaxDados]
  );

  const ticksY = 4;
  const valoresTickY = Array.from({ length: ticksY + 1 }, (_, i) => yMinDados + (i * (yMaxDados - yMinDados)) / ticksY);

  function aoMoverPonteiro(e: React.PointerEvent<SVGSVGElement>) {
    const retangulo = svgRef.current!.getBoundingClientRect();
    const xPixel = ((e.clientX - retangulo.left) / retangulo.width) * largura;
    setXApontado(Math.max(xMinDados, Math.min(xMaxDados, xDaEscala(xPixel))));
  }

  const pontosNoHover = xApontado === null ? [] : series.map((s) => ({
    serie: s,
    ponto: pontoMaisProximo(s.pontos, xApontado),
  }));

  return (
    <div>
      {series.length > 1 && (
        <ul className="legenda-grafico">
          {series.map((s) => (
            <li key={s.id}>
              <span className="linha-legenda" style={{ backgroundColor: s.cor }} />
              {s.rotulo}
            </li>
          ))}
        </ul>
      )}

      {/* Posição fixa (não segue o ponteiro) pra nunca sobrepor a
          legenda ou cortar nas bordas em telas estreitas — os valores
          continuam alcançáveis sem o hover pela tabela abaixo. */}
      <div className="tooltip-grafico" aria-live="polite">
        {xApontado !== null && pontosNoHover.some((p) => p.ponto) ? (
          <>
            <span className="tooltip-data">{formatarX(xApontado)}</span>
            {pontosNoHover.map(({ serie, ponto }) =>
              ponto ? (
                <span key={serie.id} className="tooltip-linha">
                  <span className="linha-legenda" style={{ backgroundColor: serie.cor }} />
                  <strong>{formatarY(ponto.y)}</strong>
                  {series.length > 1 ? ` ${serie.rotulo}` : ""}
                </span>
              ) : null
            )}
          </>
        ) : (
          <span className="tooltip-data">passe o dedo ou o mouse sobre o gráfico</span>
        )}
      </div>

      <svg
        ref={svgRef}
        viewBox={`0 0 ${largura} ${altura}`}
        style={{ width: "100%", height: altura, touchAction: "none" }}
        onPointerMove={aoMoverPonteiro}
        onPointerLeave={() => setXApontado(null)}
        role="img"
        aria-label="Gráfico de histórico"
      >
        {valoresTickY.map((v) => (
          <g key={v}>
            <line
              x1={MARGEM.esquerda}
              x2={largura - MARGEM.direita}
              y1={escalaY(v)}
              y2={escalaY(v)}
              stroke="#e1e0d9"
              strokeWidth={1}
            />
            <text x={MARGEM.esquerda - 6} y={escalaY(v)} textAnchor="end" dominantBaseline="middle" fontSize={11} fill="#898781">
              {formatarY(v)}
            </text>
          </g>
        ))}

        {caminhos.map((c) => (
          <path key={c.id} d={c.d} fill="none" stroke={c.cor} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
        ))}

        {xApontado !== null && (
          <line
            x1={escalaX(xApontado)}
            x2={escalaX(xApontado)}
            y1={MARGEM.topo}
            y2={altura - MARGEM.baixo}
            stroke="#c3c2b7"
            strokeWidth={1}
          />
        )}

        {xApontado !== null &&
          pontosNoHover.map(({ serie, ponto }) =>
            ponto ? (
              <circle
                key={serie.id}
                cx={escalaX(ponto.x)}
                cy={escalaY(ponto.y)}
                r={4}
                fill={serie.cor}
                stroke="#fcfcfb"
                strokeWidth={2}
              />
            ) : null
          )}

        <text x={MARGEM.esquerda} y={altura - 6} fontSize={11} fill="#898781">
          {formatarX(xMinDados)}
        </text>
        <text x={largura - MARGEM.direita} y={altura - 6} textAnchor="end" fontSize={11} fill="#898781">
          {formatarX(xMaxDados)}
        </text>
      </svg>
    </div>
  );
}
