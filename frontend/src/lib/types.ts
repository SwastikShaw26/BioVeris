// Shapes returned by the BioVeris FastAPI backend (backend/api.py).

export interface ParameterSpec {
  min?: number;
  max?: number;
  default?: number;
  unit?: string;
  description?: string;
}

export interface ModelInfo {
  model_id: string;
  name: string;
  description: string;
  version: string;
  licence: string;
  parameters: Record<string, ParameterSpec>;
}

export interface ConfigHashes {
  model_file_sha256?: string;
  parameter_config_sha256?: string;
  simulation_config_sha256?: string;
}

export interface SimulationResult {
  time: number[];
  species: Record<string, number[]>;
}

export interface Citation {
  title: string;
  authors: string;
  year: number | string;
  doi: string;
  source: string;
}

export interface Explanation {
  run_id: string;
  explanation: string;
  citations: Citation[];
  /** true = deterministic template, false = written by a language model */
  template: boolean;
  research_use_disclaimer: string;
}

export interface SpeciesDetail {
  max_absolute_difference?: number;
  within_tolerance?: boolean;
  original_length?: number;
  replay_length?: number;
  match?: boolean;
}

export interface ReplayReport {
  status: "verified" | "mismatch" | "failed";
  original_hash?: string;
  replay_hash?: string;
  output_match?: boolean;
  species_details?: Record<string, SpeciesDetail>;
  tolerance?: number;
  error?: string;
}

export interface RunConfig {
  modelId: string;
  tFinal: number;
  steps: number;
  overrides: Record<string, number>;
}

/** A finished run, cached in the browser so history survives a backend restart. */
export interface RunRecord extends RunConfig {
  runId: string;
  modelName: string;
  createdAt: number;
  hashes: ConfigHashes;
  result: SimulationResult;
  explanation?: Explanation;
  replay?: ReplayReport;
}
