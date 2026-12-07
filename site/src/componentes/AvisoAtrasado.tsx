import { estaAtrasado, formatarData } from "../util";

export default function AvisoAtrasado({ data }: { data: string }) {
  if (!estaAtrasado(data)) return null;
  return (
    <div className="aviso-atrasado">
      Dado desatualizado — última medição em {formatarData(data)}. A fonte
      (Portal Hidrológico) pode estar atrasada em publicar.
    </div>
  );
}
