export type MTOCategory =
  | "PIPE"
  | "FITTING"
  | "FLANGE"
  | "VALVE"
  | "GASKET"
  | "BOLT"
  | "SUPPORT";

export type EndType = "BW" | "SW" | "THD" | "FLGD" | "";

export type Unit = "M" | "EA" | "SET";

export interface MTOItem {
  item_no: number;
  category: MTOCategory;
  description: string;
  size_nps: string;
  schedule_rating: string;
  material_spec: string;
  end_type: EndType;
  quantity: number;
  unit: Unit;
  length_m?: number;
  confidence?: number;
  remarks: string;
}

export interface DrawingMeta {
  drawing_no: string;
  revision: string;
  line_number: string;
  nps: string;
  material_class: string;
  service: string;
}

export interface MTOSummary {
  total_pipe_length_m: number;
  fittings: number;
  flanges: number;
  valves: number;
  gaskets: number;
  bolt_sets: number;
  field_welds: number;
}

export interface MTOResponse {
  drawing_meta: DrawingMeta;
  items: MTOItem[];
  summary: MTOSummary;
  is_mock: boolean;
  processing_time_s: number;
  export_id: string;
  provider: string;
}
