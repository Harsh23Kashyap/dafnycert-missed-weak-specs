import { fmt1 } from "./estimate";

const NS = "http://www.w3.org/2000/svg";

function el(name: string, attrs: Record<string, string | number>, text?: string): SVGElement {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  if (text !== undefined) e.textContent = text;
  return e;
}

// The drawing itself carries role="img" and the spoken label (the host's static label is the fallback before data loads).
// Drawings are laid out in the host's own pixels, so labels keep their real size at every width.
function svg(host: HTMLElement, w: number, h: number, label: string): SVGSVGElement {
  const fallback = host.getAttribute("aria-label");
  if (fallback) host.dataset.label = fallback;
  host.removeAttribute("role");
  host.removeAttribute("aria-label");
  return el("svg", { viewBox: `0 0 ${w} ${h}`, width: w, height: h, role: "img", "aria-label": label, focusable: "false" }) as SVGSVGElement;
}

function size(host: HTMLElement, minH: number, ratio: number): { W: number; H: number } {
  const r = host.getBoundingClientRect();
  const W = Math.max(260, Math.floor(r.width || 560));
  const H = Math.max(minH, Math.floor(r.height > minH ? r.height : W * ratio));
  return { W, H };
}

export interface TallyInput {
  counts: number[]; // per weak method: operators that found a witness (0 = missed)
  T: number;
  unseen: number;
  lo: number;
  hi: number;
  compact?: boolean;
}

// The signature: one square per certified-weak method, stacked by how many operators caught it.
export function tally(host: HTMLElement, d: TallyInput): void {
  const maxK = Math.max(1, ...d.counts);
  const byK = Array.from({ length: maxK + 1 }, () => 0);
  d.counts.forEach((c) => { byK[c] += 1; });
  const missed = byK[0];
  const narrowHost = (host.getBoundingClientRect().width || 560) < 440;
  // on a phone the hero frame is shorter than 320px, so the drawing takes the frame's own height from 220px
  const box = size(host, d.compact ? 100 : narrowHost ? 220 : 320, d.compact ? 0.62 : 0.9);
  // a hero frame shorter than 320px (larger root text on a tablet) keeps the drawing inside it instead of cutting it
  const hh = host.getBoundingClientRect().height;
  const { W, H } = !d.compact && !narrowHost && hh >= 200 && hh < box.H ? { W: box.W, H: Math.floor(hh) } : box;
  const key: [string, string][] = [["t-found", "found by the search"], ["t-read", "found by 1 or 2"], ["t-missed", "missed"]];
  const keyW = (text: string) => 20 + text.length * 7.6 + 24;
  // the key wraps to a second line when one line would run past the drawing's right edge
  const keyRows = key.reduce((acc, [, t]) => { const last = acc[acc.length - 1]; if (last.w + keyW(t) - 24 > W - 8 && last.w > 0) acc.push({ w: keyW(t) }); else last.w += keyW(t); return acc; }, [{ w: 0 }]).length;
  const top = d.compact ? 24 : 72, foot = d.compact ? 36 : 96 + (keyRows - 1) * 24, left = 4, zeroGap = d.compact ? 24 : 40;
  const pitch = (W - left - zeroGap - 8) / (maxK + 1);
  const tallest = Math.max(...byK, Math.ceil(d.hi || 0), 1);
  const fit = (per: number) => Math.min((pitch - 2) / per, (H - top - foot) / Math.ceil(tallest / per));
  const per = fit(1) >= fit(2) ? 1 : 2;
  const cell = Math.max(2, fit(per));
  const sq = Math.max(1.5, cell - Math.max(1, cell * 0.18));
  const baseY = H - foot;
  const x0 = (k: number) => left + (k === 0 ? 0 : zeroGap + k * pitch);
  const yOf = (count: number) => baseY - (count / per) * cell;
  const s = svg(host, W, H, `Tally of ${d.counts.length} certified-weak methods by how many of ${d.T} operators found a witness; ${missed} missed; Chao2 ${fmt1(d.unseen)} (nominal 95% ${fmt1(d.lo)} to ${fmt1(d.hi)}).`);
  for (let k = 0; k <= maxK; k++) {
    for (let i = 0; i < byK[k]; i++) {
      const col = i % per, row = Math.floor(i / per);
      const cls = k === 0 ? "t-missed" : k <= 2 ? "t-read" : "t-found";
      s.appendChild(el("rect", { x: x0(k) + col * cell, y: baseY - (row + 1) * cell, width: sq, height: sq, rx: Math.min(2, sq / 4), class: cls }));
    }
  }
  const bx = x0(0) + per * cell + (d.compact ? 8 : 14);
  if (d.hi > 0) {
    s.appendChild(el("line", { x1: bx, x2: bx, y1: yOf(d.lo), y2: yOf(d.hi), class: "t-bracket" }));
    for (const v of [d.lo, d.hi]) s.appendChild(el("line", { x1: bx - 6, x2: bx + 6, y1: yOf(v), y2: yOf(v), class: "t-bracket" }));
  }
  s.appendChild(el("rect", { x: bx - 7, y: yOf(d.unseen) - 2.5, width: 14, height: 5, class: "t-est" }));
  s.appendChild(el("line", { x1: left, x2: W - 4, y1: baseY + 4, y2: baseY + 4, class: "t-axis" }));
  const ticks = [0, 1, 2, 5, 10, 15, 20, 25].filter((k) => k <= maxK && (pitch >= 14 || k % 5 === 0 || k === 1));
  for (const k of ticks) s.appendChild(el("text", { x: x0(k) + (per * cell) / 2, y: baseY + 24, class: "t-label", "text-anchor": "middle" }, String(k)));
  if (d.compact) {
    s.appendChild(el("text", { x: left, y: 16, class: "t-note" }, `${missed} missed, Chao2 ${fmt1(d.unseen)}`));
    host.replaceChildren(s);
    return;
  }
  s.appendChild(el("text", { x: left, y: baseY + 48, class: "t-label" }, `operators that found a witness, of ${d.T}`));
  s.appendChild(el("text", { x: left, y: 24, class: "t-note t-strong" }, W < 440 ? `${missed} missed, Chao2 ${fmt1(d.unseen)}` : `${missed} missed, Chao2 estimate ${fmt1(d.unseen)}`));
  s.appendChild(el("text", { x: left, y: 52, class: "t-note" }, W < 440 ? `nominal 95%: ${fmt1(d.lo)} to ${fmt1(d.hi)}` : `nominal 95% interval ${fmt1(d.lo)} to ${fmt1(d.hi)}, from the counts at 1 and 2`));
  let kx = left;
  let ky = baseY + 72;
  for (const [cls, text] of key) {
    if (kx > left && kx + keyW(text) - 24 > W - 8) { kx = left; ky += 24; }
    s.appendChild(el("rect", { x: kx, y: ky, width: 12, height: 12, rx: 2, class: cls }));
    s.appendChild(el("text", { x: kx + 20, y: ky + 11, class: "t-label" }, text));
    kx += keyW(text);
  }
  host.replaceChildren(s);
}

export interface RulerRow { name: string; short: string; value: number; lo?: number; hi?: number; band?: [number, number]; }

// Each estimator's unseen count on one axis, beside the truth (missed) and the class (a) count.
export function ruler(host: HTMLElement, rows: RulerRow[], truth: number, reach: number, label: string): void {
  const { W, H } = size(host, 300, 0.75);
  const narrow = W < 480;
  const left = narrow ? 108 : 200, right = 16, top = 72, bottom = 48;
  const rowH = (H - top - bottom) / rows.length;
  const max = Math.max(30, Math.ceil((Math.max(truth, ...rows.map((r) => r.hi ?? r.value)) + 2) / 5) * 5);
  const x = (v: number) => left + (v / max) * (W - left - right);
  const s = svg(host, W, H, label);
  for (let v = 0; v <= max; v += narrow ? 10 : 5) {
    s.appendChild(el("line", { x1: x(v), x2: x(v), y1: top - 8, y2: H - bottom + 8, class: "t-grid" }));
    s.appendChild(el("text", { x: x(v), y: H - bottom + 28, class: "t-label", "text-anchor": "middle" }, String(v)));
  }
  s.appendChild(el("text", { x: left, y: H - 4, class: "t-label" }, "unseen weak specifications"));
  s.appendChild(el("line", { x1: x(truth), x2: x(truth), y1: 32, y2: H - bottom + 8, class: "t-truth" }));
  s.appendChild(el("text", { x: x(truth), y: 24, class: "t-note t-strong", "text-anchor": "end" }, `${truth} missed`));
  s.appendChild(el("line", { x1: x(reach), x2: x(reach), y1: 56, y2: H - bottom + 8, class: "t-reach" }));
  s.appendChild(el("text", { x: x(reach) + 6, y: 52, class: "t-note" }, `${reach} class (a)`));
  rows.forEach((r, i) => {
    const y = top + i * rowH + rowH / 2;
    s.appendChild(el("text", { x: 0, y: y + 5, class: "t-row" }, narrow ? r.short : r.name));
    if (r.band) s.appendChild(el("rect", { x: x(r.band[0]), y: y - 9, width: Math.max(1, x(r.band[1]) - x(r.band[0])), height: 18, rx: 3, class: "t-band" }));
    if (r.lo !== undefined && r.hi !== undefined) {
      s.appendChild(el("line", { x1: x(r.lo), x2: x(r.hi), y1: y, y2: y, class: "t-ci" }));
      for (const v of [r.lo, r.hi]) s.appendChild(el("line", { x1: x(v), x2: x(v), y1: y - 6, y2: y + 6, class: "t-ci" }));
    }
    s.appendChild(el("circle", { cx: x(r.value), cy: y, r: 6, class: "t-dot" }));
  });
  host.replaceChildren(s);
}

export interface MccRow { system: string; paper: number; replay: number; }

// Paper against replay for each system, on the MCC axis, for all methods and for the clean subset.
export function mcc(host: HTMLElement, groups: { title: string; rows: MccRow[] }[], label: string): void {
  const { W, H } = size(host, 320, 0.8);
  const narrow = W < 480;
  const left = narrow ? 96 : 120, right = narrow ? 64 : 136, top = 16, bottom = 64;
  const x = (v: number) => left + v * (W - left - right);
  const n = groups.reduce((a, g) => a + g.rows.length + 1, 0);
  const rowH = (H - top - bottom) / n;
  const s = svg(host, W, H, label);
  for (let v = 0; v <= 1.0001; v += narrow ? 0.5 : 0.25) {
    s.appendChild(el("line", { x1: x(v), x2: x(v), y1: top, y2: H - bottom + 8, class: "t-grid" }));
    s.appendChild(el("text", { x: x(v), y: H - bottom + 28, class: "t-label", "text-anchor": "middle" }, v === 0 ? "0" : v.toFixed(2).replace(/0$/, "")));
  }
  s.appendChild(el("text", { x: W / 2, y: H - 4, class: "t-label", "text-anchor": "middle" }, "MCC, weak as the positive class"));
  let row = 0;
  for (const g of groups) {
    s.appendChild(el("text", { x: 0, y: top + row * rowH + rowH * 0.62, class: "t-note t-strong" }, g.title));
    row += 1;
    for (const r of g.rows) {
      const y = top + row * rowH + rowH / 2;
      s.appendChild(el("text", { x: 0, y: y + 5, class: "t-row" }, r.system));
      s.appendChild(el("line", { x1: x(0), x2: x(r.replay), y1: y, y2: y, class: "t-stem" }));
      s.appendChild(el("circle", { cx: x(r.paper), cy: y, r: 9, class: "t-ring" }));
      s.appendChild(el("circle", { cx: x(r.replay), cy: y, r: 5, class: "t-dot" }));
      const same = r.paper.toFixed(4) === r.replay.toFixed(4);
      s.appendChild(el("text", { x: W, y: y + 5, class: "t-label", "text-anchor": "end" }, narrow ? r.replay.toFixed(4) : same ? `${r.replay.toFixed(4)} both` : `${r.paper.toFixed(4)} and ${r.replay.toFixed(4)}`));
      row += 1;
    }
  }
  host.replaceChildren(s);
}

// Absolute error of each estimator against the true missed count; the baseline is reporting nothing.
export function errbars(host: HTMLElement, rows: { name: string; err: number }[], label: string): void {
  const { W, H } = size(host, 200, 0.62);
  const left = 112, right = 40, top = 8, bottom = 8;
  const max = Math.max(...rows.map((r) => r.err));
  const rowH = (H - top - bottom) / rows.length;
  const s = svg(host, W, H, label);
  rows.forEach((r, i) => {
    const y = top + i * rowH;
    const w = Math.max(2, (r.err / max) * (W - left - right));
    s.appendChild(el("text", { x: 0, y: y + rowH / 2 + 5, class: "t-row" }, r.name));
    s.appendChild(el("rect", { x: left, y: y + rowH * 0.22, width: w, height: rowH * 0.56, rx: 3, class: i === 0 ? "t-base" : "t-bar" }));
    s.appendChild(el("text", { x: left + w + 6, y: y + rowH / 2 + 5, class: "t-label" }, r.err.toFixed(r.err % 1 ? 1 : 0)));
  });
  host.replaceChildren(s);
}

export interface AccPoint { k: number; detected: number; estimate: number; }

// Detected and estimated totals as operators are added one at a time; the step drawn so far is solid.
export function accumulation(host: HTMLElement, pts: AccPoint[], step: number, weak: number, label: string): void {
  const { W, H } = size(host, 120, 0.5);
  const left = 48, right = 16, top = 24, bottom = 44;
  const T = pts.length;
  const ymax = Math.ceil((Math.max(weak, ...pts.map((p) => p.estimate)) + 10) / 50) * 50;
  const x = (k: number) => left + ((k - 1) / Math.max(1, T - 1)) * (W - left - right);
  const y = (v: number) => H - bottom - (v / ymax) * (H - top - bottom);
  const s = svg(host, W, H, label);
  for (let v = 0; v <= ymax; v += 100) {
    s.appendChild(el("line", { x1: left, x2: W - right, y1: y(v), y2: y(v), class: "t-grid" }));
    s.appendChild(el("text", { x: left - 8, y: y(v) + 4, class: "t-label", "text-anchor": "end" }, String(v)));
  }
  s.appendChild(el("line", { x1: left, x2: W - right, y1: y(weak), y2: y(weak), class: "t-truth" }));
  s.appendChild(el("text", { x: W - right, y: y(weak) - 8, class: "t-note", "text-anchor": "end" }, `${weak} certified weak`));
  const upto = pts.slice(0, step);
  const path = (key: "detected" | "estimate") => upto.map((p, i) => `${i ? "L" : "M"}${x(p.k).toFixed(1)},${y(p[key]).toFixed(1)}`).join(" ");
  if (upto.length) {
    s.appendChild(el("path", { d: path("estimate"), class: "t-line-est" }));
    s.appendChild(el("path", { d: path("detected"), class: "t-line-det" }));
    const last = upto[upto.length - 1];
    s.appendChild(el("circle", { cx: x(last.k), cy: y(last.detected), r: 4, class: "t-dot" }));
  }
  for (const k of [1, Math.round(T / 2), T]) s.appendChild(el("text", { x: x(k), y: H - bottom + 18, class: "t-label", "text-anchor": "middle" }, String(k)));
  s.appendChild(el("text", { x: left, y: H - 6, class: "t-label" }, "operators added"));
  host.replaceChildren(s);
}

export interface SweepSize { size: number; p2: number; p50: number; p97: number; share: number; }

// AMENDMENT-2 Part A by set size: Chao2 band (2.5th to 97.5th percentile) and median, then the share holding 27.
export function sweep(host: HTMLElement, rows: SweepSize[], truth: number, label: string): void {
  const { W, H } = size(host, 340, 0.78);
  const narrow = W < 480;
  const left = 48, right = narrow ? 16 : 24, top = 40, gap = 56, bottom = 52;
  const stripH = Math.max(72, Math.round((H - top - gap - bottom) * 0.3));
  const mainH = H - top - gap - bottom - stripH;
  const lo = rows[0].size, hi = rows[rows.length - 1].size;
  const ymax = Math.ceil((Math.max(truth, ...rows.map((r) => r.p97)) + 3) / 10) * 10;
  const x = (k: number) => left + ((k - lo) / (hi - lo)) * (W - left - right);
  const y = (v: number) => top + mainH - (v / ymax) * mainH;
  const sTop = top + mainH + gap;
  const sy = (f: number) => sTop + stripH - f * stripH;
  const s = svg(host, W, H, label);
  for (let v = 0; v <= ymax; v += 10) {
    s.appendChild(el("line", { x1: left, x2: W - right, y1: y(v), y2: y(v), class: "t-grid" }));
    s.appendChild(el("text", { x: left - 8, y: y(v) + 4, class: "t-label", "text-anchor": "end" }, String(v)));
  }
  s.appendChild(el("text", { x: 0, y: 16, class: "t-label" }, narrow ? "Chao2 estimate, unseen" : "Chao2 estimate of unseen weak specifications"));
  const band = rows.map((r, i) => `${i ? "L" : "M"}${x(r.size).toFixed(1)},${y(r.p97).toFixed(1)}`).join(" ")
    + " " + rows.slice().reverse().map((r) => `L${x(r.size).toFixed(1)},${y(r.p2).toFixed(1)}`).join(" ") + " Z";
  s.appendChild(el("path", { d: band, class: "t-band" }));
  s.appendChild(el("path", { d: rows.map((r, i) => `${i ? "L" : "M"}${x(r.size).toFixed(1)},${y(r.p50).toFixed(1)}`).join(" "), class: "t-line-det" }));
  s.appendChild(el("line", { x1: left, x2: W - right, y1: y(truth), y2: y(truth), class: "t-truth" }));
  s.appendChild(el("text", { x: W - right, y: y(truth) - 8, class: "t-note t-strong", "text-anchor": "end" }, `${truth} missed`));
  const first = rows[0], last = rows[rows.length - 1];
  s.appendChild(el("circle", { cx: x(first.size), cy: y(first.p50), r: 6, class: "t-dot" }));
  s.appendChild(el("circle", { cx: x(last.size), cy: y(last.p50), r: 6, class: "t-dot" }));
  s.appendChild(el("text", { x: x(first.size) + 12, y: y(first.p50) + 22, class: "t-note" }, `deployed 12: ${fmt1(first.p50)}`));
  s.appendChild(el("text", { x: x(last.size) - 4, y: y(last.p50) - 14, class: "t-note", "text-anchor": "end" }, `all 34: ${fmt1(last.p50)}`));
  // coverage strip
  for (const f of [0, 0.5, 1]) {
    s.appendChild(el("line", { x1: left, x2: W - right, y1: sy(f), y2: sy(f), class: "t-grid" }));
    s.appendChild(el("text", { x: left - 8, y: sy(f) + 4, class: "t-label", "text-anchor": "end" }, `${Math.round(f * 100)}%`));
  }
  s.appendChild(el("text", { x: 0, y: sTop - 16, class: "t-label" }, `sets whose interval holds the ${truth}`));
  const bw = Math.max(3, ((W - left - right) / (hi - lo)) * 0.62);
  for (const r of rows) {
    const h = Math.max(r.share > 0 ? 1.5 : 0, r.share * stripH);
    if (h > 0) s.appendChild(el("rect", { x: x(r.size) - bw / 2, y: sy(0) - h, width: bw, height: h, rx: Math.min(2, bw / 4), class: "t-bar" }));
  }
  const ticks = narrow ? [12, 18, 24, 30, 34] : [12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34];
  for (const k of ticks) s.appendChild(el("text", { x: x(k), y: H - bottom + 24, class: "t-label", "text-anchor": "middle" }, String(k)));
  s.appendChild(el("text", { x: left, y: H - 4, class: "t-label" }, "operators in the set"));
  host.replaceChildren(s);
}
