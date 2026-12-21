import type { Cohort, Estimates } from "./data";

// Same formulas as the sealed study code: bias-corrected Chao2 with Chao's log-normal interval, iChao2,
// and the first- and second-order incidence jackknife (the second cut at 0, as the run record does).
const Z975 = 1.959963984540054;

export function estimates(T: number, counts: number[]): Estimates {
  const q = [0, 0, 0, 0, 0];
  for (const c of counts) if (c >= 1 && c <= 4) q[c] += 1;
  const [, q1, q2, q3, q4] = q;
  const a = (T - 1) / T;
  const f0 = (a * q1 * (q1 - 1)) / (2 * (q2 + 1));
  const v = f0 + (a * a * q1 * (2 * q1 - 1) ** 2) / (4 * (q2 + 1) ** 2) + (a * a * q1 * q1 * q2 * (q1 - 1) ** 2) / (4 * (q2 + 1) ** 4);
  let lo = 0, hi = 0;
  if (f0 > 0 && v > 0) {
    const c = Math.exp(Z975 * Math.sqrt(Math.log(1 + v / (f0 * f0))));
    lo = f0 / c; hi = f0 * c;
  }
  const q4d = q4 || 1;
  const ichao = f0 + ((T - 3) / (4 * T)) * (q3 / q4d) * Math.max(q1 - ((T - 3) / (2 * (T - 1))) * ((q2 * q3) / q4d), 0);
  const jack1 = (q1 * (T - 1)) / T;
  const jack2 = Math.max(0, (q1 * (2 * T - 3)) / T - (q2 * (T - 2) ** 2) / (T * (T - 1)));
  return { T, S_obs: counts.length, Q1: q1, Q2: q2, Q3: q3, Q4: q4, chao2_unseen: f0, chao2_var: v,
    chao2_lognormal_lo: lo, chao2_lognormal_hi: hi, ichao2_unseen: ichao, jack1_unseen: jack1, jack2_unseen: jack2 };
}

export interface SetResult {
  operators: string[];
  est: Estimates;
  weak: number;
  missed: number;
  missedReachable: number;
  counts: number[]; // per method: how many chosen operators found a witness
}

export function evaluate(cohort: Cohort, chosen: Set<number>): SetResult {
  const counts = cohort.methods.map((m) => m[4].filter((i) => chosen.has(i)).length);
  let weak = 0, missed = 0, reach = 0;
  cohort.methods.forEach((m, i) => {
    if (!m[2]) return;
    weak += 1;
    if (counts[i] === 0) { missed += 1; reach += m[9]; }
  });
  const ops = cohort.operators.filter((_, i) => chosen.has(i));
  return { operators: ops, est: estimates(chosen.size, counts.filter((c) => c > 0)), weak, missed, missedReachable: reach, counts };
}

export const fmt1 = (x: number): string => (Math.round(x * 10) / 10).toFixed(1);
