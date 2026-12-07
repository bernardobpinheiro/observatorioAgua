import { useEffect, useState } from "react";

type Estado<T> =
  | { status: "carregando" }
  | { status: "erro"; erro: string }
  | { status: "ok"; dados: T };

// GitHub Pages de projeto serve o site num subcaminho
// (/observatorioAgua/), não na raiz — BASE_URL já reflete o `base` do
// vite.config.ts, então todo fetch de dado estático passa por aqui em
// vez de um caminho absoluto fixo começando em "/".
export function caminhoDados(relativo: string): string {
  return `${import.meta.env.BASE_URL}dados/${relativo}`;
}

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
