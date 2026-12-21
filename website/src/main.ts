import "./base.css";
import "./fonts.css";
import "./style.css";
import "./figures.css";
import { loadData, type Cohort, type StudyData } from "./data";
import { evaluate, fmt1 } from "./estimate";
import { tally, ruler, mcc, errbars, sweep } from "./figures";
import { Bench, PREFS_KEY } from "./bench";
import { readPrefs, writePrefs } from "./prefs";

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const app2 = document.querySelector<HTMLElement>("#app2")!;
const app3 = document.querySelector<HTMLElement>("#app3")!;
let bench: Bench | null = null;
let heroView: "all" | "deployed" = "all";
let loaded: StudyData | null = null;

// Every number printed in the page's own copy must be one of its claim's display values.
function checkClaimSpans(data: StudyData): void {
  const byId = new Map(data.claims.map((c) => [c.id, c.display_values]));
  document.querySelectorAll<HTMLElement>("[data-claim]").forEach((s) => {
    const vals = byId.get(s.dataset.claim || "");
    if (!vals || !vals.includes(s.textContent!.trim())) console.warn(`claim span ${s.dataset.claim} shows "${s.textContent}" outside its display values`);
  });
}

function claimNumber(data: StudyData, id: string, value: string): number {
  const c = data.claims.find((x) => x.id === id);
  if (!c || !c.display_values.includes(value)) throw new Error(`claim ${id} has no display value ${value}`);
  return Number(value.replace(/,/g, ""));
}

function weakCounts(c: Cohort, chosen: Set<number>): number[] {
  const r = evaluate(c, chosen);
  return c.methods.map((m, i) => (m[2] ? r.counts[i] : -1)).filter((n) => n >= 0);
}

// the page's written label for a figure, kept in data-label once the drawing takes it over
function labelOf(sel: string, fallback: string): string {
  const host = document.querySelector<HTMLElement>(sel)!;
  return host.dataset.label || host.getAttribute("aria-label") || fallback;
}

function renderFigures(data: StudyData): void {
  const sel = data.cohorts.selection_set;
  const all = new Set(sel.operators.map((_, i) => i));
  const e = sel.summary.all_operators;
  const s = sel.summary;
  const dep = new Set(sel.operators.map((o, i) => (data.deployed.includes(o) ? i : -1)).filter((i) => i >= 0));
  const d12 = s.deployed_12_operators.estimates;
  const heroHost = document.querySelector<HTMLElement>("[data-tally='hero']")!;
  if (heroView === "deployed") tally(heroHost, { counts: weakCounts(sel, dep), T: d12.T, unseen: d12.chao2_unseen, lo: d12.chao2_lognormal_lo, hi: d12.chao2_lognormal_hi });
  else tally(heroHost, { counts: weakCounts(sel, all), T: e.T, unseen: e.chao2_unseen, lo: e.chao2_lognormal_lo, hi: e.chao2_lognormal_hi });
  document.querySelectorAll<HTMLButtonElement>("[data-hero-view]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.heroView === heroView)));
  ruler(document.querySelector<HTMLElement>("[data-ruler='selection_set']")!, [
    { name: "Report nothing", short: "Nothing", value: 0 },
    { name: "Chao2", short: "Chao2", value: e.chao2_unseen, lo: e.chao2_lognormal_lo, hi: e.chao2_lognormal_hi, band: [s.bootstrap_chao2["pooled_2.5"], s.bootstrap_chao2["pooled_97.5"]] },
    { name: "iChao2", short: "iChao2", value: e.ichao2_unseen },
    { name: "Jackknife, first order", short: "Jackknife 1", value: e.jack1_unseen, band: [s.bootstrap_jack1["pooled_2.5"], s.bootstrap_jack1["pooled_97.5"]] },
    { name: "Jackknife, second order", short: "Jackknife 2", value: e.jack2_unseen },
  ], s.true_missed, s.missed_reachable_class_a,
  `Estimator ruler on the Selection Set: dots are unseen counts, lines the Chao2 log-normal interval, shaded bands the file-cluster bootstrap. Chao2 ${fmt1(e.chao2_unseen)}, first-order jackknife ${fmt1(e.jack1_unseen)}, against ${s.true_missed} missed and ${s.missed_reachable_class_a} in class (a).`);

  const n = (v: string, id: string) => claimNumber(data, id, v);
  mcc(document.querySelector<HTMLElement>("[data-mcc]")!, [
    { title: "All 3,910 methods", rows: [
      { system: "DafnyCert", paper: n("0.9004", "C14"), replay: n("0.9004", "C14") },
      { system: "VEB-Check", paper: n("0.6569", "C14"), replay: n("0.6569", "C14") },
      { system: "ProofPulse", paper: n("0.4881", "C14"), replay: n("0.4881", "C14") },
    ] },
    { title: "Clean subset", rows: [
      { system: "DafnyCert", paper: n("0.9226", "C16"), replay: n("0.9226", "C16") },
      { system: "VEB-Check", paper: n("0.8837", "C16"), replay: n("0.8837", "C16") },
      { system: "ProofPulse", paper: n("0.5228", "C16"), replay: n("0.5228", "C16") },
    ] },
  ], labelOf("[data-mcc]", "MCC, paper against replay"));

  tally(document.querySelector<HTMLElement>("[data-mini='deployed']")!, { counts: weakCounts(sel, dep), T: d12.T, unseen: d12.chao2_unseen, lo: d12.chao2_lognormal_lo, hi: d12.chao2_lognormal_hi, compact: true });
  const ds = data.cohorts.dafny_synthesis;
  const de = ds.summary.all_operators;
  tally(document.querySelector<HTMLElement>("[data-mini='dafny_synthesis']")!, { counts: weakCounts(ds, new Set(ds.operators.map((_, i) => i))), T: de.T, unseen: de.chao2_unseen, lo: de.chao2_lognormal_lo, hi: de.chao2_lognormal_hi, compact: true });
  const rows = Object.entries(data.sweep.by_size).map(([k, v]) => ({ size: Number(k), p2: v.chao2_percentiles["2.5"], p50: v.chao2_percentiles["50"], p97: v.chao2_percentiles["97.5"], share: v.share_interval_contains_M }))
    .sort((a, b) => a.size - b.size);
  sweep(document.querySelector<HTMLElement>("[data-sweep]")!, rows, data.sweep.M, labelOf("[data-sweep]", "Chao2 by operator-set size"));
  const err = s.abs_error;
  errbars(document.querySelector<HTMLElement>("[data-errbars]")!, [
    { name: "Nothing", err: err.naive_zero },
    { name: "Chao2", err: err.chao2_unseen },
    { name: "iChao2", err: err.ichao2_unseen },
    { name: "Jackknife 1", err: err.jack1_unseen },
    { name: "Jackknife 2", err: err.jack2_unseen },
  ], labelOf("[data-errbars]", "Absolute error of each estimator"));
}

function render(data: StudyData): void {
  loaded = data;
  checkClaimSpans(data);
  renderFigures(data);
  bench = new Bench(document.querySelector<HTMLElement>("main")!, app, app2, app3, data);
  let last = window.innerWidth;
  let t: number | undefined;
  window.addEventListener("resize", () => {
    if (Math.abs(window.innerWidth - last) < 8) return;
    last = window.innerWidth;
    window.clearTimeout(t);
    t = window.setTimeout(() => { renderFigures(data); bench?.redraw(); }, 120);
  });
  // larger text changes the hero frame's height without a width change; redraw so the tally keeps to its frame
  const hero = document.querySelector<HTMLElement>("[data-tally='hero']")!;
  let lastH = hero.getBoundingClientRect().height;
  new ResizeObserver(() => {
    const h = hero.getBoundingClientRect().height;
    if (Math.abs(h - lastH) < 8) return;
    lastH = h;
    window.clearTimeout(t);
    t = window.setTimeout(() => renderFigures(data), 120);
  }).observe(hero.parentElement!);
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading the saved records";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    app.hidden = false;
    app2.hidden = false;
    app3.hidden = false;
    render(data);
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
  } catch {
    app.hidden = true;
    app2.hidden = true;
    app3.hidden = true;
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

function setupTheme(): void {
  const btn = document.querySelector<HTMLButtonElement>("#theme")!;
  const root = document.documentElement;
  const dark = () => root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  const label = () => btn.setAttribute("aria-label", dark() ? "Switch to the light theme" : "Switch to the dark theme");
  label();
  btn.addEventListener("click", () => {
    root.dataset.theme = dark() ? "light" : "dark";
    writePrefs(PREFS_KEY, { ...readPrefs<Record<string, unknown>>(PREFS_KEY, {}), theme: root.dataset.theme });
    label();
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", label);
}

function setupCaseLinks(): void {
  document.querySelectorAll<HTMLAnchorElement>("a[data-case]").forEach((a) => a.addEventListener("click", () => {
    const [file, method] = (a.dataset.case || "").split("|");
    bench?.showCase(file, method);
  }));
}

// the hero switch redraws the same 431 squares for the other operator set; it waits for the data like the figures
function setupHeroSwitch(): void {
  document.querySelectorAll<HTMLButtonElement>("[data-hero-view]").forEach((b) => b.addEventListener("click", () => {
    heroView = b.dataset.heroView === "deployed" ? "deployed" : "all";
    if (loaded) renderFigures(loaded);
    else document.querySelectorAll<HTMLButtonElement>("[data-hero-view]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
  }));
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
setupHeroSwitch();
setupTheme();
setupCaseLinks();
void start();
