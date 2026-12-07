export interface AcudeSituacao {
  id: number;
  nome: string;
  municipio: string;
  bacia: string;
  capacidade_hm3: number;
  latitude: number;
  longitude: number;
  data: string;
  nivel_m: number;
  volume_hm3: number;
  volume_perc: number;
  acima_capacidade: boolean;
}

export interface SituacaoAtual {
  fonte: string;
  gerado_em: string;
  acudes: AcudeSituacao[];
}

export interface MedicaoDiaria {
  data: string;
  nivel_m: number;
  volume_hm3: number;
  volume_perc: number;
  acima_capacidade: boolean;
}

export interface AcudeMetadados {
  id: number;
  nome: string;
  municipio: string;
  bacia: string;
  capacidade_hm3: number;
  latitude: number;
  longitude: number;
  ano_construcao: number | null;
}

export interface AcudeDetalhe {
  fonte: string;
  gerado_em: string;
  acude: AcudeMetadados;
  serie: MedicaoDiaria[];
}

export interface BaciaSituacao {
  bacia: string;
  num_acudes: number;
  capacidade_total_hm3: number;
  volume_total_hm3: number;
  volume_perc: number;
}

export interface Bacias {
  fonte: string;
  gerado_em: string;
  bacias: BaciaSituacao[];
}

export interface BaciaMedicaoDiaria {
  data: string;
  num_acudes: number;
  capacidade_total_hm3: number;
  volume_total_hm3: number;
  volume_perc: number;
}

export interface BaciaSerie {
  fonte: string;
  gerado_em: string;
  bacia: string;
  serie: BaciaMedicaoDiaria[];
}
