import { useEffect, useState } from "react";

type Estado<T> =
  | { status: "carregando" }
  | { status: "erro"; erro: string }
  | { status: "ok"; dados: T };

export function usarDados<T>(caminho: string): Estado<T> {
  const [estado, setEstado] = useState<Estado<T>>({ status: "carregando" });

  useEffect(() => {
    setEstado({ status: "carregando" });
    fetch(caminho)
      .then((resp) => {
        if (!resp.ok) throw new Error(`${caminho}: HTTP ${resp.status}`);
        return resp.json();
      })
      .then((dados: T) => setEstado({ status: "ok", dados }))
      .catch((e) => setEstado({ status: "erro", erro: String(e) }));
  }, [caminho]);

  return estado;
}
