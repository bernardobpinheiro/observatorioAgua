import { caminhoDados, usarDados } from "../usarDados";
import type { SituacaoAtual } from "../tipos";
import { formatarData } from "../util";

export default function Rodape() {
  const estado = usarDados<SituacaoAtual>(caminhoDados("situacao-atual.json"));

  return (
    <footer className="rodape">
      {estado.status === "ok" && (
        <p>Dados atualizados em {formatarData(estado.dados.gerado_em.slice(0, 10))} · fonte: {estado.dados.fonte}</p>
      )}
      <p>
        O Portal Hidrológico (Cogerh/Funceme) continua sendo a referência oficial — este site
        analisa os dados públicos, não os substitui.
      </p>
    </footer>
  );
}
