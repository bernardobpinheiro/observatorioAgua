import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import PaginaInicial from "./paginas/PaginaInicial";
import PaginaAcude from "./paginas/PaginaAcude";
import PaginaBacia from "./paginas/PaginaBacia";
import Rodape from "./componentes/Rodape";
import "./App.css";

export default function App() {
  return (
    <BrowserRouter basename={import.meta.env.BASE_URL}>
      <header className="cabecalho">
        <Link to="/" className="titulo">
          Observatório Hídrico do Ceará
        </Link>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<PaginaInicial />} />
          <Route path="/acude/:id" element={<PaginaAcude />} />
          <Route path="/bacia/:nome" element={<PaginaBacia />} />
        </Routes>
      </main>
      <Rodape />
    </BrowserRouter>
  );
}
