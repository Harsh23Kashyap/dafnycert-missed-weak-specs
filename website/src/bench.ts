import type { Cohort, StudyData } from "./data";
import { evaluate, estimates, fmt1, type SetResult } from "./estimate";
import { tally, accumulation, type AccPoint } from "./figures";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";

type CohortId = "selection_set" | "dafny_synthesis";
type Filter = "missed" | "few" | "weak" | "all";

export const PREFS_KEY = "dafnycert-unseen-prefs";
interface Prefs { theme?: string; cohort: CohortId; a: string[] | null; b: string[] | null; edit: "a" | "b"; }

const COHORT_NAMES: Record<CohortId, string> = { selection_set: "Selection Set", dafny_synthesis: "Dafny-Synthesis" };
const ICON = {
  plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  play: '<path d="M5 5a2 2 0 0 1 3.008-1.728l11.997 6.998a2 2 0 0 1 .003 3.458l-12 7A2 2 0 0 1 5 19z"/>',
  pause: '<rect x="14" y="3" width="5" height="18" rx="1"/><rect x="5" y="3" width="5" height="18" rx="1"/>',
  reset: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
  download: '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
};
const icon = (name: keyof typeof ICON, cls = "icon") => `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICON[name]}</svg>`;

function h<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, html = ""): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (html) e.innerHTML = html;
  return e;
}

export class Bench {
  private cohortId: CohortId;
  private sets: { a: Set<number>; b: Set<number> } = { a: new Set(), b: new Set() };
  private edit: "a" | "b";
  private filter: Filter = "missed";
  private query = "";
  private selected = -1;
  private playback: Playback | null = null;
  private playStep = 0;
  private prefs: Prefs;

  constructor(private root: HTMLElement, private hostA: HTMLElement, private hostB: HTMLElement, private hostC: HTMLElement, private data: StudyData) {
    this.prefs = readPrefs<Prefs>(PREFS_KEY, { cohort: "selection_set", a: null, b: null, edit: "b" });
    this.cohortId = this.prefs.cohort === "dafny_synthesis" ? "dafny_synthesis" : "selection_set";
    this.edit = this.prefs.edit === "a" ? "a" : "b";
    this.resetSets(this.prefs.a, this.prefs.b);
    this.build();
  }

  private get cohort(): Cohort { return this.data.cohorts[this.cohortId]; }

  private resetSets(a: string[] | null, b: string[] | null): void {
    const ops = this.cohort.operators;
    const pick = (names: string[] | null, fallback: number[]) => {
      if (!Array.isArray(names)) return new Set(fallback);
      const idx = names.map((n) => ops.indexOf(n)).filter((i) => i >= 0);
      return new Set(idx);
    };
    const all = ops.map((_, i) => i);
    const deployed = ops.map((o, i) => (this.data.deployed.includes(o) ? i : -1)).filter((i) => i >= 0);
    this.sets = { a: pick(a, all), b: pick(b, deployed) };
  }

  private save(): void {
    const ops = this.cohort.operators;
    const cur = readPrefs<Prefs>(PREFS_KEY, this.prefs);
    this.prefs = { ...cur, cohort: this.cohortId, edit: this.edit,
      a: [...this.sets.a].sort((x, y) => x - y).map((i) => ops[i]), b: [...this.sets.b].sort((x, y) => x - y).map((i) => ops[i]) };
    writePrefs(PREFS_KEY, this.prefs);
  }

  private build(): void {
    this.hostA.replaceChildren();
    this.hostB.replaceChildren();
    this.hostC.replaceChildren();
    const sets = h("div", { class: "bpanel bench__sets span-6" });
    sets.innerHTML = `
      <h3>Operator sets A and B</h3>
      <div class="field-row">
        <div class="field"><label for="cohort">Cohort</label>
          <select id="cohort"><option value="selection_set">Selection Set (primary)</option><option value="dafny_synthesis">Dafny-Synthesis (development)</option></select></div>
        <div class="field"><span class="label" id="edit-label">Edit</span>
          <div class="seg" role="group" aria-labelledby="edit-label"><button type="button" id="edit-a" aria-pressed="false">Set A</button><button type="button" id="edit-b" aria-pressed="false">Set B</button></div></div>
      </div>
      <div class="preset-row" role="group" aria-label="Presets for the set being edited">
        <button type="button" class="btn btn--secondary" data-preset="all">All operators</button>
        <button type="button" class="btn btn--secondary" data-preset="deployed">Deployed 12</button>
        <button type="button" class="btn btn--secondary" data-preset="none">Clear set</button>
      </div>
      <details class="operator-picker"${window.matchMedia("(min-width: 640px)").matches ? " open" : ""}>
        <summary>Choose individual operators</summary>
        <fieldset class="toggles" id="toggles"><legend class="label" id="toggles-legend"></legend></fieldset>
      </details>`;
    const cases = h("div", { class: "bpanel bench__cases span-6 start-7" });
    cases.innerHTML = `
      <h3>Methods in the cohort</h3>
      <p class="legend-line" id="case-label-note">The certificate determines whether a method is weak or strong. Words in its source filename do not determine that label.</p>
      <div class="seg" role="group" aria-label="Which methods to list">
        <button type="button" data-filter="missed" aria-pressed="true">Missed</button><button type="button" data-filter="few" aria-pressed="false">Caught once or twice</button><button type="button" data-filter="weak" aria-pressed="false">All weak</button><button type="button" data-filter="all" aria-pressed="false">All</button>
      </div>
      <div class="field case-search"><label for="case-search">Find a method or file</label><input id="case-search" type="search" autocomplete="off" spellcheck="false"></div>
      <p class="legend-line" id="case-count" aria-live="polite"></p>
      <ul class="case-list grow" id="cases" role="listbox" tabindex="0" aria-label="Methods"></ul>
      <div class="empty" id="cases-empty" hidden><p>No method matches this filter.</p><button type="button" class="btn btn--secondary" id="cases-reset">Show all methods</button></div>`;
    const ev = h("div", { class: "bpanel bench__evidence span-6", id: "evidence" });
    const cmp = h("div", { class: "bpanel bench__compare span-6 start-7" });
    cmp.innerHTML = `
      <h3>Estimates for set A and set B</h3>
      <div class="scroll-region" role="region" aria-labelledby="cmp-caption" tabindex="0"><table class="cmp" id="cmp"><caption id="cmp-caption">Computed in your browser from the per-method records</caption></table></div>
      <p class="msg" id="cmp-msg" role="status"></p>
      <div class="mini-wrap"><div class="mini" id="mini"></div></div>
      <div class="export-row">
        <button type="button" class="btn btn--primary" id="export">${icon("download")}Download the record</button>
        <p id="export-status" role="status"></p>
      </div>`;
    const play = h("div", { class: "bench__play-controls span-6 copy" });
    play.innerHTML = `
      <p>Set A's operators enter one at a time, the one that catches the most methods on its own first. The solid line counts the methods caught so far. The dashed line adds the Chao2 estimate of the ones still unseen.</p>
      <div class="play-row">
        <button type="button" class="btn btn--secondary" id="play">${icon("play")}Play</button>
        <button type="button" class="btn btn--secondary" id="pause">${icon("pause")}Pause</button>
        <button type="button" class="btn btn--secondary" id="reset" aria-label="Reset playback">${icon("reset")}Reset</button>
      </div>
      <div class="field"><label for="step">Operators added</label><input type="range" id="step" min="1" value="1"></div>
      <p id="playstate" role="status">Playback stopped</p>`;
    const accFrame = h("figure", { class: "bpanel span-6 start-7 bench__play" });
    accFrame.innerHTML = `<div class="acc" id="acc"></div>`;
    this.hostA.append(sets, cases);
    this.hostB.append(ev, cmp);
    this.hostC.append(play, accFrame);
    this.wire();
    this.refreshAll();
  }

  private $<T extends HTMLElement>(sel: string): T { return this.root.querySelector(sel) as T; }

  private wire(): void {
    const cohortSel = this.$<HTMLSelectElement>("#cohort");
    cohortSel.value = this.cohortId;
    cohortSel.addEventListener("change", () => {
      this.cohortId = cohortSel.value as CohortId;
      this.resetSets(null, null);
      this.selected = -1;
      this.save();
      this.refreshAll();
    });
    for (const which of ["a", "b"] as const) {
      this.$("#edit-" + which).addEventListener("click", () => { this.edit = which; this.save(); this.refreshToggles(); });
    }
    this.root.querySelectorAll<HTMLButtonElement>("[data-preset]").forEach((b) => b.addEventListener("click", () => {
      const ops = this.cohort.operators;
      const p = b.dataset.preset;
      this.sets[this.edit] = new Set(p === "all" ? ops.map((_, i) => i) : p === "deployed" ? ops.map((o, i) => (this.data.deployed.includes(o) ? i : -1)).filter((i) => i >= 0) : []);
      this.changed();
    }));
    this.root.querySelectorAll<HTMLButtonElement>("[data-filter]").forEach((b) => b.addEventListener("click", () => {
      this.filter = b.dataset.filter as Filter;
      this.root.querySelectorAll<HTMLButtonElement>("[data-filter]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      this.refreshCases();
    }));
    const search = this.$<HTMLInputElement>("#case-search");
    search.addEventListener("input", () => { this.query = search.value.trim().toLowerCase(); this.refreshCases(); });
    this.$("#cases-reset").addEventListener("click", () => {
      search.value = ""; this.query = ""; this.filter = "all";
      this.root.querySelectorAll<HTMLButtonElement>("[data-filter]").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.filter === "all")));
      this.refreshCases();
      this.$("#cases").focus();
    });
    const list = this.$<HTMLUListElement>("#cases");
    list.addEventListener("click", (e) => {
      const li = (e.target as HTMLElement).closest<HTMLLIElement>("li[data-i]");
      if (li) this.select(Number(li.dataset.i), true);
    });
    list.addEventListener("keydown", (e) => {
      const items = [...list.querySelectorAll<HTMLLIElement>("li[data-i]")];
      if (!items.length) return;
      let at = items.findIndex((li) => Number(li.dataset.i) === this.selected);
      if (e.key === "ArrowDown") at = Math.min(items.length - 1, at + 1);
      else if (e.key === "ArrowUp") at = Math.max(0, at - 1);
      else if (e.key === "Home") at = 0;
      else if (e.key === "End") at = items.length - 1;
      else return;
      e.preventDefault();
      this.select(Number(items[Math.max(0, at)].dataset.i), true);
    });
    this.$("#export").addEventListener("click", () => this.exportRecord());
    this.$("#play").addEventListener("click", () => this.playback?.play());
    this.$("#pause").addEventListener("click", () => this.playback?.pause());
    this.$("#reset").addEventListener("click", () => this.playback?.reset());
    const step = this.$<HTMLInputElement>("#step");
    step.addEventListener("input", () => { this.playback?.pause(); this.playback?.jump(Number(step.value) - 1); });
  }

  redraw(): void { this.refreshResults(); this.setupPlayback(); }

  showCase(file: string, method: string): void {
    if (this.cohortId !== "selection_set") {
      this.cohortId = "selection_set";
      this.$<HTMLSelectElement>("#cohort").value = this.cohortId;
      this.resetSets(null, null);
      this.refreshAll();
    }
    const i = this.cohort.methods.findIndex((m) => m[0] === file && m[1] === method);
    if (i < 0) return;
    this.filter = "all"; this.query = "";
    this.$<HTMLInputElement>("#case-search").value = "";
    this.root.querySelectorAll<HTMLButtonElement>("[data-filter]").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.filter === "all")));
    this.refreshCases();
    this.select(i, false);
  }

  private changed(): void { this.save(); this.refreshToggles(); this.refreshCases(); this.refreshResults(); this.refreshEvidence(); this.setupPlayback(); }

  private refreshAll(): void { this.refreshToggles(); this.refreshCases(); this.refreshResults(); this.refreshEvidence(); this.setupPlayback(); }

  private soloCounts(): number[] {
    const c = this.cohort, n = c.operators.map(() => 0);
    for (const m of c.methods) for (const i of m[4]) n[i] += 1;
    return n;
  }

  private refreshToggles(): void {
    const fs = this.$("#toggles");
    const set = this.sets[this.edit];
    this.$("#edit-a").setAttribute("aria-pressed", String(this.edit === "a"));
    this.$("#edit-b").setAttribute("aria-pressed", String(this.edit === "b"));
    this.$("#toggles-legend").textContent = `Operators in set ${this.edit.toUpperCase()} (${set.size} of ${this.cohort.operators.length} on). Each number is the methods it catches on its own.`;
    fs.querySelectorAll(".tog").forEach((t) => t.remove());
    const solo = this.soloCounts();
    this.cohort.operators.forEach((op, i) => {
      const on = set.has(i);
      const b = h("button", { type: "button", class: "tog", "data-op": op, "aria-pressed": String(on) },
        `<span class="tog__mark" aria-hidden="true">${icon("plus", "tog__plus")}${icon("check", "tog__tick")}</span>${op}<span class="tog__n"><span class="visually-hidden">, catches </span>${solo[i]}</span>`);
      if (this.playback?.isPlaying()) b.setAttribute("disabled", "");
      b.addEventListener("click", () => {
        if (set.has(i)) set.delete(i); else set.add(i);
        this.changed();
        (this.root.querySelector(`.tog[data-op="${op}"]`) as HTMLElement | null)?.focus();
      });
      fs.appendChild(b);
    });
  }

  private matches(i: number, counts: number[]): boolean {
    const m = this.cohort.methods[i];
    if (this.filter === "missed" && !(m[2] && counts[i] === 0)) return false;
    if (this.filter === "few" && !(counts[i] === 1 || counts[i] === 2)) return false;
    if (this.filter === "weak" && !m[2]) return false;
    if (this.query && !(m[0] + " " + m[1]).toLowerCase().includes(this.query)) return false;
    return true;
  }

  private refreshCases(): void {
    const res = evaluate(this.cohort, this.sets.a);
    const list = this.$<HTMLUListElement>("#cases");
    const idx = this.cohort.methods.map((_, i) => i).filter((i) => this.matches(i, res.counts));
    list.replaceChildren(...idx.map((i) => {
      const m = this.cohort.methods[i];
      const li = h("li", { role: "option", id: `case-${i}`, "data-i": String(i), "aria-selected": String(i === this.selected) });
      const name = h("span", { class: "case__m" });
      name.textContent = `${m[1]}, ${m[0].split("/").pop()}`;
      const n = h("span", { class: "case__n" });
      n.textContent = `${res.counts[i]} of ${this.sets.a.size}`;
      li.append(name, n);
      return li;
    }));
    const empty = idx.length === 0;
    this.$("#cases-empty").hidden = !empty;
    list.hidden = empty;
    this.$("#case-count").textContent = `${idx.length} of ${this.cohort.methods.length} methods listed. The right number is how many set A operators found a witness.`;
    if (empty) {
      this.selected = -1;
      list.removeAttribute("aria-activedescendant");
      this.refreshEvidence();
      return;
    }
    if (!idx.includes(this.selected)) this.select(idx[0], false);
    else if (this.selected >= 0) list.setAttribute("aria-activedescendant", `case-${this.selected}`);
  }

  private select(i: number, focusList: boolean): void {
    this.selected = i;
    const list = this.$<HTMLUListElement>("#cases");
    list.querySelectorAll("li[data-i]").forEach((li) => li.setAttribute("aria-selected", String(Number((li as HTMLElement).dataset.i) === i)));
    list.setAttribute("aria-activedescendant", `case-${i}`);
    const li = list.querySelector<HTMLElement>(`#case-${i}`);
    if (li) {
      const top = li.offsetTop, bottom = top + li.offsetHeight;
      if (top < list.scrollTop) list.scrollTop = top;
      else if (bottom > list.scrollTop + list.clientHeight) list.scrollTop = bottom - list.clientHeight;
    }
    if (focusList) list.focus();
    this.refreshEvidence();
  }

  private refreshEvidence(): void {
    const ev = this.$("#evidence");
    const m = this.cohort.methods[this.selected];
    if (!m) { ev.innerHTML = `<h3>Evidence for one method</h3><p class="msg">Pick a method from the list to see its operator row.</p>`; return; }
    const [file, method, weak, hasE1, det, gen, alive, inputs, status, reach] = m;
    const inA = det.filter((i) => this.sets.a.has(i)).length;
    const label = weak ? "certified weak (a witness certificate ships)" : "certified strong (a proof certificate ships)";
    let verdict: string;
    if (!weak) verdict = "Strong methods are never caught, so they never enter the estimate.";
    else if (inA > 0) verdict = `Caught by ${inA} of the ${this.sets.a.size} operators in set A.`;
    else if (!hasE1) verdict = "Missed, class (b): no E1 record exists for this method.";
    else if (reach) verdict = "Missed, class (a): in this run it had admissible inputs and a live mutant, and no witness turned up.";
    else verdict = `Missed, class (b): the run ended with status ${status} and ${inputs} admissible inputs.`;
    ev.innerHTML = `<h3 id="evidence-title"></h3>
      <dl class="facts">
        <dt>File</dt><dd id="ev-file"></dd>
        <dt>Certificate</dt><dd>${label}</dd>
        <dt>E1 run</dt><dd>${hasE1 ? `status ${status}, ${gen.length} operators made a mutant, ${alive} mutants stayed alive, ${inputs} admissible inputs` : "no record"}</dd>
        <dt>Reading</dt><dd>${verdict}</dd>
      </dl>
      <ul class="oprow" aria-label="Operators for this method"></ul>
      <p class="legend-line">Filled: a mutant from this operator had a witness. Outlined: it made a mutant, no witness. Dashed: no mutant. Faded: not in set A.</p>`;
    (ev.querySelector("#evidence-title") as HTMLElement).textContent = `Evidence for ${method}`;
    (ev.querySelector("#ev-file") as HTMLElement).textContent = file;
    const row = ev.querySelector(".oprow") as HTMLElement;
    const hits = new Set(det), made = new Set(gen);
    this.cohort.operators.forEach((op, i) => {
      const kind = hits.has(i) ? "is-hit" : made.has(i) ? "is-gen" : "";
      const li = h("li", { class: [kind, this.sets.a.has(i) ? "" : "is-off"].join(" ").trim() });
      li.textContent = op;
      const said = hits.has(i) ? "witness found" : made.has(i) ? "mutant, no witness" : "no mutant";
      li.setAttribute("aria-label", `${op}: ${said}${this.sets.a.has(i) ? "" : ", not in set A"}`);
      row.appendChild(li);
    });
  }

  private results(): { a: SetResult; b: SetResult } {
    return { a: evaluate(this.cohort, this.sets.a), b: evaluate(this.cohort, this.sets.b) };
  }

  private refreshResults(): void {
    const { a, b } = this.results();
    const ok = (r: SetResult) => r.est.T >= 2;
    const cell = (r: SetResult, f: (r: SetResult) => string) => (ok(r) ? f(r) : "needs 2 operators");
    const rows: [string, string, (r: SetResult) => string][] = [
      ["Operators", "T", (r) => String(r.est.T)],
      ["Methods caught", "S", (r) => String(r.est.S_obs)],
      ["Missed, from the certificates", "missed", (r) => String(r.missed)],
      ["Of them class (a)", "reach", (r) => String(r.missedReachable)],
      ["Caught by exactly 1 or 2", "q", (r) => `${r.est.Q1} and ${r.est.Q2}`],
      ["Chao2 unseen, nominal 95% interval", "chao2", (r) => `${fmt1(r.est.chao2_unseen)} (${fmt1(r.est.chao2_lognormal_lo)} to ${fmt1(r.est.chao2_lognormal_hi)})`],
      ["iChao2 unseen", "ichao2", (r) => fmt1(r.est.ichao2_unseen)],
      ["Jackknife, first order", "jack1", (r) => fmt1(r.est.jack1_unseen)],
      ["Jackknife, second order", "jack2", (r) => fmt1(r.est.jack2_unseen)],
      ["Chao2 short of the missed by", "gap", (r) => fmt1(r.missed - r.est.chao2_unseen)],
    ];
    const t = this.$<HTMLTableElement>("#cmp");
    t.querySelectorAll("thead, tbody").forEach((x) => x.remove());
    const thead = h("thead", {}, `<tr><th scope="col">Measure</th><th scope="col">Set A</th><th scope="col">Set B</th></tr>`);
    const tbody = h("tbody");
    for (const [name, key, f] of rows) {
      const tr = h("tr");
      const th = h("th", { scope: "row" }); th.textContent = name;
      const ta = h("td", { id: `cmp-a-${key}` }); ta.textContent = key === "T" ? String(a.est.T) : cell(a, f);
      const tb = h("td", { id: `cmp-b-${key}` }); tb.textContent = key === "T" ? String(b.est.T) : cell(b, f);
      tr.append(th, ta, tb); tbody.append(tr);
    }
    t.append(thead, tbody);
    const msg = this.$("#cmp-msg");
    const exp = this.$<HTMLButtonElement>("#export");
    if (!ok(a) || !ok(b)) {
      msg.textContent = "Pick at least 2 operators in each set: Chao2 and the jackknives need two occasions.";
      exp.disabled = true;
    } else {
      msg.textContent = `${COHORT_NAMES[this.cohortId]}: with set A the estimate falls short of the missed count by ${fmt1(a.missed - a.est.chao2_unseen)}. With set B it falls short by ${fmt1(b.missed - b.est.chao2_unseen)}.`;
      exp.disabled = false;
    }
    const weakCounts = this.cohort.methods.map((m, i) => (m[2] ? a.counts[i] : -1)).filter((c) => c >= 0);
    const mini = this.$("#mini");
    if (ok(a)) tally(mini, { counts: weakCounts, T: a.est.T, unseen: a.est.chao2_unseen, lo: a.est.chao2_lognormal_lo, hi: a.est.chao2_lognormal_hi, compact: true });
    else mini.replaceChildren();
  }

  private accPoints(): AccPoint[] {
    const c = this.cohort;
    const solo = this.soloCounts();
    const order = [...this.sets.a].sort((x, y) => solo[y] - solo[x] || c.operators[x].localeCompare(c.operators[y]));
    const pts: AccPoint[] = [];
    const counts = c.methods.map(() => 0);
    order.forEach((op, k) => {
      c.methods.forEach((m, i) => { if (m[4].includes(op)) counts[i] += 1; });
      const det = counts.filter((x) => x > 0);
      const e = k + 1 >= 2 ? estimates(k + 1, det) : null;
      pts.push({ k: k + 1, detected: det.length, estimate: det.length + (e ? e.chao2_unseen : 0) });
    });
    return pts;
  }

  private setupPlayback(): void {
    this.playback?.dispose();
    const pts = this.accPoints();
    const step = this.$<HTMLInputElement>("#step");
    const acc = this.$("#acc");
    const state = this.$("#playstate");
    const weak = this.cohort.summary.certified_weak;
    const playBtn = this.$<HTMLButtonElement>("#play");
    if (pts.length < 2) {
      step.disabled = true; playBtn.disabled = true;
      state.textContent = "Playback needs at least 2 operators in set A.";
      acc.replaceChildren();
      this.playback = null;
      return;
    }
    step.disabled = false; playBtn.disabled = false;
    step.max = String(pts.length);
    const draw = (i: number) => {
      this.playStep = i + 1;
      step.value = String(i + 1);
      const p = pts[i];
      accumulation(acc, pts, i + 1, weak, `After ${p.k} of ${pts.length} operators: ${p.detected} methods caught, ${fmt1(p.estimate)} with the Chao2 estimate added, against ${weak} certified weak.`);
    };
    this.playback = new Playback(pts.length, 450, draw, (s) => {
      const where = `${this.playStep} of ${pts.length} operators`;
      state.textContent = s === "playing" ? `Playing: ${where}` : s === "paused" ? `Playback paused at ${where}` : `Playback done: ${where}`;
      this.root.querySelectorAll<HTMLButtonElement>(".tog").forEach((b) => { b.disabled = s === "playing"; });
    });
    this.playback.jump(pts.length - 1);
    state.textContent = reducedMotion.matches ? `Showing all ${pts.length} operators. Move the slider to step through them.` : "Playback stopped";
  }

  private exportRecord(): void {
    const { a, b } = this.results();
    const status = this.$("#export-status");
    if (a.est.T < 2 || b.est.T < 2) { status.textContent = "Pick at least 2 operators in each set before you download."; return; }
    const m = this.cohort.methods[this.selected];
    const pack = (r: SetResult) => ({ operators: r.operators, T: r.est.T, S_obs: r.est.S_obs, Q1: r.est.Q1, Q2: r.est.Q2, Q3: r.est.Q3, Q4: r.est.Q4,
      true_missed: r.missed, missed_within_reach: r.missedReachable, chao2_unseen: r.est.chao2_unseen, chao2_lognormal_lo: r.est.chao2_lognormal_lo,
      chao2_lognormal_hi: r.est.chao2_lognormal_hi, ichao2_unseen: r.est.ichao2_unseen, jack1_unseen: r.est.jack1_unseen, jack2_unseen: r.est.jack2_unseen });
    const payload = {
      kind: "dafnycert-unseen-estimate",
      computed_in: "browser, from data.json per-method E1 rows",
      cohort: this.cohortId,
      sets: { a: pack(a), b: pack(b) },
      selected_case: m ? { file: m[0], method: m[1], weak: m[2] === 1,
        detecting_in_a: m[4].filter((i) => this.sets.a.has(i)).map((i) => this.cohort.operators[i]),
        detecting_in_b: m[4].filter((i) => this.sets.b.has(i)).map((i) => this.cohort.operators[i]) } : null,
    };
    try {
      downloadJson(`dafnycert-unseen-estimate-${this.cohortId}.json`, payload, this.data, ["C1", "C2", "C3", "C5", "C7", "C8", "C9"]);
      status.textContent = "Saved the estimate record as a JSON file. tools/check_export.py recomputes it from the same data.";
    } catch (err) {
      status.textContent = `The record could not be saved: ${(err as Error).message}`;
    }
  }
}
