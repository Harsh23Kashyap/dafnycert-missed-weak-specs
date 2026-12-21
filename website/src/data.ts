// Loads public/data.json, which build/project_data.py writes from validated results only.
export interface Estimates {
  T: number; S_obs: number; Q1: number; Q2: number; Q3: number; Q4: number;
  chao2_unseen: number; chao2_var: number; chao2_lognormal_lo: number; chao2_lognormal_hi: number;
  ichao2_unseen: number; jack1_unseen: number; jack2_unseen: number;
}

// file, method, weak, has E1 record, detecting operator indices, operator indices with a mutant, alive mutants,
// admissible inputs, run status, reached by the run
export type MethodRow = [string, string, number, number, number[], number[], number, number, string, number];

export interface Cohort {
  operators: string[];
  summary: {
    role: string; methods: number; files: number; certified_weak: number; detected: number; detected_strong: number;
    true_missed: number; missed_reachable_class_a: number; missed_unreachable_class_b: number;
    methods_without_e1_record: number; outcome: string; all_operators: Estimates;
    abs_error: Record<string, number>;
    bootstrap_chao2: { "pooled_2.5": number; "pooled_97.5": number; resamples: number };
    bootstrap_jack1: { "pooled_2.5": number; "pooled_97.5": number; resamples: number };
    deployed_12_operators: { operators_present: string[]; detected: number; true_missed: number; estimates: Estimates };
  };
  methods: MethodRow[];
}

export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  claims: { id: string; text: string; display_values: string[] }[];
  deployed: string[];
  cohorts: Record<"selection_set" | "dafny_synthesis", Cohort>;
  provenance: Record<string, unknown>;
  sweep: {
    M: number; S_obs: number; sets: number;
    by_size: Record<string, { sets: number; chao2_percentiles: Record<string, number>; share_interval_contains_M: number }>;
  };
}

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as StudyData;
  if (data.schema !== 1 || !Array.isArray(data.claims) || !data.cohorts?.selection_set?.methods || !data.sweep?.by_size) throw new Error("unexpected data shape");
  return data;
}
