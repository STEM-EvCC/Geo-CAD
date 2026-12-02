// Open a DXF drawing (from TS 82 CAD, AutoCAD or Geo-CAD 3D itself) as flat shapes you can drop into a sketch.
// Reads LINE, ARC, CIRCLE, LWPOLYLINE and POLYLINE (with bulges), ELLIPSE and SPLINE (as short straight pieces).
// Words that are already outlines (TS 82 CAD's TEXT tool) come in as polylines; TEXT entities, blocks and
// hatches are counted and skipped.

const UNIT_MM = { 1: 25.4, 2: 304.8, 4: 1, 5: 10, 6: 1000, 8: 0.0000254, 9: 0.0254, 10: 914.4 };
export const UNIT_NAMES = { 1: 'inches', 2: 'feet', 4: 'millimeters', 5: 'centimeters', 6: 'meters', 8: 'microinches', 9: 'mils', 10: 'yards' };

function pairs(text) {
  const lines = text.replace(/\r\n?/g, '\n').split('\n');
  const out = [];
  for (let i = 0; i + 1 < lines.length; i += 2) {
    const code = parseInt(lines[i].trim(), 10);
    if (Number.isNaN(code)) { i -= 1; continue; } // resync on a stray line
    out.push([code, lines[i + 1].replace(/\s+$/, '')]);
  }
  return out;
}

// Looks like a DXF? (used to tell a drawing from a part file when the name has no extension)
export function looksLikeDXF(text) {
  const head = text.slice(0, 4000);
  return /(^|\n)\s*0\s*\r?\n\s*SECTION\s*(\r?\n)/.test(head) || /(^|\n)\s*999\s*\r?\n/.test(head.slice(0, 200));
}

export function parseDXF(text) {
  const P = pairs(text);
  const res = { units: null, unitScale: 1, unitsFromFile: false, shapes: [], skipped: {}, skippedByLayer: {}, layers: {} };
  let curLayer = '0';
  const skip = (t) => {
    res.skipped[t] = (res.skipped[t] || 0) + 1;
    const L = res.skippedByLayer[curLayer] || (res.skippedByLayer[curLayer] = {});
    L[t] = (L[t] || 0) + 1;
  };
  // header: $INSUNITS
  for (let i = 0; i < P.length - 1; i++) {
    if (P[i][0] === 9 && P[i][1].trim() === '$INSUNITS') {
      for (let j = i + 1; j < Math.min(P.length, i + 4); j++) if (P[j][0] === 70) { res.units = parseInt(P[j][1], 10); break; }
      break;
    }
    if (P[i][0] === 0 && P[i][1] === 'ENDSEC' && i > 0) { /* keep looking: header may not be first */ }
  }
  if (res.units && UNIT_MM[res.units]) { res.unitScale = UNIT_MM[res.units]; res.unitsFromFile = true; }
  // entities section
  let i = 0, inEnt = false;
  const ents = [];
  while (i < P.length) {
    const [c, v] = P[i];
    if (c === 0 && v === 'SECTION' && P[i + 1] && P[i + 1][0] === 2) { inEnt = P[i + 1][1].trim() === 'ENTITIES'; i += 2; continue; }
    if (c === 0 && v === 'ENDSEC') { inEnt = false; i++; continue; }
    if (inEnt && c === 0) {
      const ent = { type: v.trim(), g: [] };
      i++;
      while (i < P.length && P[i][0] !== 0) { ent.g.push(P[i]); i++; }
      ents.push(ent);
      continue;
    }
    i++;
  }
  // POLYLINE + VERTEX ... SEQEND
  for (let k = 0; k < ents.length; k++) {
    const e = ents[k];
    const layer = (first(e.g, 8) || '0').trim();
    curLayer = layer;
    const add = (s) => { s.layer = layer; res.shapes.push(s); res.layers[layer] = (res.layers[layer] || 0) + 1; };
    const ex = ocs(e.g);
    try {
      switch (e.type) {
        case 'LINE': {
          const a = [num(e.g, 10), num(e.g, 20)], b = [num(e.g, 11), num(e.g, 21)];
          add({ t: 'line', a, b });
          break;
        }
        case 'CIRCLE': {
          add({ t: 'circle', c: ex([num(e.g, 10), num(e.g, 20)]), r: Math.abs(num(e.g, 40)) });
          break;
        }
        case 'ARC': {
          let a0 = num(e.g, 50) * Math.PI / 180, a1 = num(e.g, 51) * Math.PI / 180;
          const c = ex([num(e.g, 10), num(e.g, 20)]);
          if (ex.flip) { const t0 = Math.PI - a1, t1 = Math.PI - a0; a0 = t0; a1 = t1; }
          add({ t: 'arc', c, r: Math.abs(num(e.g, 40)), a0, a1 });
          break;
        }
        case 'LWPOLYLINE': {
          const flags = int(e.g, 70);
          const verts = [];
          for (const [gc, gv] of e.g) {
            if (gc === 10) verts.push({ x: +gv, y: 0, b: 0 });
            else if (gc === 20 && verts.length) verts[verts.length - 1].y = +gv;
            else if (gc === 42 && verts.length) verts[verts.length - 1].b = +gv;
          }
          polyShapes(verts.map(p => { const q = ex([p.x, p.y]); return { x: q[0], y: q[1], b: ex.flip ? -p.b : p.b }; }), !!(flags & 1)).forEach(add);
          break;
        }
        case 'POLYLINE': {
          const flags = int(e.g, 70);
          const verts = [];
          let j = k + 1;
          for (; j < ents.length && ents[j].type === 'VERTEX'; j++) {
            const vf = int(ents[j].g, 70);
            if (vf & 16) continue; // spline frame control point
            verts.push({ x: num(ents[j].g, 10), y: num(ents[j].g, 20), b: num(ents[j].g, 42) });
          }
          if (j < ents.length && ents[j].type === 'SEQEND') j++;
          k = j - 1;
          if (flags & (16 | 64)) { skip('mesh'); break; }
          polyShapes(verts.map(p => { const q = ex([p.x, p.y]); return { x: q[0], y: q[1], b: ex.flip ? -p.b : p.b }; }), !!(flags & 1)).forEach(add);
          break;
        }
        case 'ELLIPSE': {
          const c = [num(e.g, 10), num(e.g, 20)], m = [num(e.g, 11), num(e.g, 21)];
          const ratio = num(e.g, 40) || 1;
          let t0 = num(e.g, 41), t1 = e.g.some(g => g[0] === 42) ? num(e.g, 42) : Math.PI * 2;
          const R = Math.hypot(m[0], m[1]), rot = Math.atan2(m[1], m[0]);
          let sw = t1 - t0; while (sw <= 1e-9) sw += Math.PI * 2;
          const full = Math.abs(sw - Math.PI * 2) < 1e-6;
          if (Math.abs(ratio - 1) < 1e-9 && full) { add({ t: 'circle', c, r: R }); break; }
          const n = Math.max(12, Math.ceil(72 * sw / (Math.PI * 2)));
          const pts = [];
          for (let s = 0; s <= n; s++) {
            const t = t0 + sw * s / n, x = R * Math.cos(t), y = R * ratio * Math.sin(t);
            pts.push([c[0] + x * Math.cos(rot) - y * Math.sin(rot), c[1] + x * Math.sin(rot) + y * Math.cos(rot)]);
          }
          if (full) pts[pts.length - 1] = pts[0];
          for (let s = 0; s < pts.length - 1; s++) add({ t: 'line', a: pts[s], b: pts[s + 1], approx: true });
          break;
        }
        case 'SPLINE': {
          const pts = splinePoints(e.g);
          if (pts.length < 2) { skip('SPLINE'); break; }
          for (let s = 0; s < pts.length - 1; s++) add({ t: 'line', a: pts[s], b: pts[s + 1], approx: true });
          break;
        }
        case 'VERTEX': case 'SEQEND': break;
        case 'TEXT': case 'MTEXT': case 'ATTRIB': case 'ATTDEF': skip('TEXT'); break;
        case 'INSERT': skip('INSERT'); break;
        case 'HATCH': case 'SOLID': case 'DIMENSION': case 'LEADER': case 'MLEADER': case 'POINT': case 'VIEWPORT': case '3DFACE': case 'IMAGE': case 'WIPEOUT': skip(e.type); break;
        default: skip(e.type);
      }
    } catch (err) { skip(e.type); }
  }
  return res;
}

function first(g, code) { for (const [c, v] of g) if (c === code) return v; return null; }
function num(g, code) { const v = first(g, code); return v == null ? 0 : parseFloat(v); }
function int(g, code) { const v = first(g, code); return v == null ? 0 : parseInt(v, 10); }

// Object coordinate system: 2D entities drawn with the extrusion pointing down (a mirrored arc in AutoCAD) flip x.
function ocs(g) {
  const z = first(g, 230);
  const flip = z != null && parseFloat(z) < 0;
  const f = (p) => flip ? [-p[0], p[1]] : p;
  f.flip = flip;
  return f;
}

// Polyline vertices with bulges -> lines and arcs. A bulge is tan(included angle / 4); positive turns left (CCW).
function polyShapes(verts, closed) {
  const out = [];
  const n = verts.length;
  if (n < 2) return out;
  const m = closed ? n : n - 1;
  for (let i = 0; i < m; i++) {
    const p = verts[i], q = verts[(i + 1) % n];
    const a = [p.x, p.y], b = [q.x, q.y];
    if (Math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-9) continue;
    if (Math.abs(p.b) < 1e-9) { out.push({ t: 'line', a, b }); continue; }
    out.push(bulgeArc(a, b, p.b));
  }
  return out;
}
export function bulgeArc(a, b, bulge) {
  const th = 4 * Math.atan(bulge);              // signed included angle
  const dx = b[0] - a[0], dy = b[1] - a[1], ch = Math.hypot(dx, dy);
  const h = (ch / 2) / Math.tan(th / 2);        // signed distance from chord midpoint to center (left of a->b)
  const cx = (a[0] + b[0]) / 2 - dy / ch * h, cy = (a[1] + b[1]) / 2 + dx / ch * h;
  const r = Math.hypot(a[0] - cx, a[1] - cy);
  const s = Math.atan2(a[1] - cy, a[0] - cx), e = Math.atan2(b[1] - cy, b[0] - cx);
  // keep arcs counterclockwise: a clockwise bulge runs from b back to a
  return bulge > 0 ? { t: 'arc', c: [cx, cy], r, a0: s, a1: e } : { t: 'arc', c: [cx, cy], r, a0: e, a1: s };
}

// SPLINE: NURBS evaluated with de Boor, or the fit points if there are no control points.
function splinePoints(g) {
  const deg = int(g, 71) || 3;
  const knots = [], ctrl = [], w = [], fit = [];
  let mode = '';
  for (const [c, v] of g) {
    if (c === 40) knots.push(+v);
    else if (c === 41) w.push(+v);
    else if (c === 10) { ctrl.push([+v, 0]); mode = 'c'; }
    else if (c === 20 && mode === 'c' && ctrl.length) ctrl[ctrl.length - 1][1] = +v;
    else if (c === 11) { fit.push([+v, 0]); mode = 'f'; }
    else if (c === 21 && mode === 'f' && fit.length) fit[fit.length - 1][1] = +v;
  }
  if (ctrl.length < deg + 1 || knots.length !== ctrl.length + deg + 1) return fit;
  const W = ctrl.map((_, i) => w[i] || 1);
  const t0 = knots[deg], t1 = knots[knots.length - deg - 1];
  const spans = Math.max(1, ctrl.length - deg);
  const n = Math.min(400, spans * 16);
  const out = [];
  for (let s = 0; s <= n; s++) {
    const t = Math.min(t1 - 1e-12 * Math.max(1, Math.abs(t1)), t0 + (t1 - t0) * s / n);
    let k = deg; while (k < ctrl.length - 1 && knots[k + 1] <= t) k++;
    const d = [];
    for (let j = 0; j <= deg; j++) { const P = ctrl[k - deg + j], ww = W[k - deg + j]; d.push([P[0] * ww, P[1] * ww, ww]); }
    for (let r = 1; r <= deg; r++) for (let j = deg; j >= r; j--) {
      const i = k - deg + j, den = knots[i + deg - r + 1] - knots[i];
      const al = den === 0 ? 0 : (t - knots[i]) / den;
      d[j] = [(1 - al) * d[j - 1][0] + al * d[j][0], (1 - al) * d[j - 1][1] + al * d[j][1], (1 - al) * d[j - 1][2] + al * d[j][2]];
    }
    out.push([d[deg][0] / d[deg][2], d[deg][1] / d[deg][2]]);
  }
  if (s_closed(g)) out[out.length - 1] = out[0];
  return out;
}
function s_closed(g) { return (int(g, 70) & 1) === 1; }

// Which layers to bring in by default: the cut lines. Names from TS 82 CAD and the course's AutoCAD template.
const NEVER = new Set(['DIMS', 'NOTES', 'BED', 'TITLE', 'DEFPOINTS', 'DRAWN']);
export function defaultLayers(layers) {
  const names = Object.keys(layers);
  const up = (s) => s.toUpperCase();
  if (names.some(n => up(n) === 'CUT')) return new Set(names.filter(n => up(n) === 'CUT'));
  const keep = names.filter(n => !NEVER.has(up(n)));
  return new Set(keep.length ? keep : names);
}

export function shapeBounds(shapes) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const add = (x, y) => { if (x < x0) x0 = x; if (y < y0) y0 = y; if (x > x1) x1 = x; if (y > y1) y1 = y; };
  for (const s of shapes) {
    if (s.t === 'line') { add(...s.a); add(...s.b); }
    else if (s.t === 'circle') { add(s.c[0] - s.r, s.c[1] - s.r); add(s.c[0] + s.r, s.c[1] + s.r); }
    else {
      let sw = s.a1 - s.a0; while (sw <= 1e-12) sw += Math.PI * 2;
      const n = Math.max(8, Math.ceil(sw / (Math.PI / 16)));
      for (let i = 0; i <= n; i++) { const t = s.a0 + sw * i / n; add(s.c[0] + s.r * Math.cos(t), s.c[1] + s.r * Math.sin(t)); }
    }
  }
  return { x0, y0, x1, y1 };
}

// Put shapes into a sketch as fixed geometry (exact sizes from the drawing). Shared corners become one point.
// tr maps a drawing point (in file units) to sketch millimeters.
export function addShapesToSketch(sk, shapes, tr) {
  const TOL = 0.005; // mm: TS 82 CAD stores trimmed corners rounded to 4 decimals
  const grid = new Map();
  const key = (x, y) => Math.round(x / TOL) + ',' + Math.round(y / TOL);
  const pid = () => 'p' + (sk.nid++), eid = () => 'e' + (sk.nid++);
  const point = (x, y) => {
    const kx = Math.round(x / TOL), ky = Math.round(y / TOL);
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      const id = grid.get((kx + i) + ',' + (ky + j));
      if (id) { const p = sk.pts[id]; if (Math.hypot(p.x - x, p.y - y) <= TOL) return id; }
    }
    const id = pid();
    sk.pts[id] = { x, y, fixed: true, ref: true };
    grid.set(key(x, y), id);
    return id;
  };
  let lines = 0, arcs = 0, circles = 0;
  const arcEnt = (c, r, a0, a1) => {
    const cid = point(c[0], c[1]);
    const C = sk.pts[cid];
    const a = point(C.x + r * Math.cos(a0), C.y + r * Math.sin(a0));
    const b = point(C.x + r * Math.cos(a1), C.y + r * Math.sin(a1));
    if (a === b) return false;
    // snap end points onto the circle exactly so the arc's two radii agree
    for (const id of [a, b]) {
      const P = sk.pts[id], d = Math.hypot(P.x - C.x, P.y - C.y);
      if (Math.abs(d - r) > 1e-9 && d > 0) { P.x = C.x + (P.x - C.x) * r / d; P.y = C.y + (P.y - C.y) * r / d; }
    }
    sk.ents.push({ id: eid(), t: 'arc', c: cid, a, b, ref: true, noR: true });
    return true;
  };
  for (const s0 of shapes) {
    if (s0.t === 'line') {
      const a = tr(s0.a), b = tr(s0.b);
      if (Math.hypot(b[0] - a[0], b[1] - a[1]) < TOL) continue;
      const ia = point(a[0], a[1]), ib = point(b[0], b[1]);
      if (ia === ib) continue;
      sk.ents.push({ id: eid(), t: 'line', a: ia, b: ib, ref: true });
      lines++;
    } else if (s0.t === 'circle') {
      const c = tr(s0.c), r = s0.r * tr.scale;
      if (r < TOL) continue;
      // a circle comes in as two half circles, so its size is fixed as well as its center
      if (arcEnt(c, r, 0, Math.PI) && arcEnt(c, r, Math.PI, Math.PI * 2)) circles++;
    } else {
      const c = tr(s0.c), r = s0.r * tr.scale;
      let a0 = s0.a0, a1 = s0.a1;
      let sw = a1 - a0; while (sw <= 1e-12) sw += Math.PI * 2; while (sw > Math.PI * 2 + 1e-12) sw -= Math.PI * 2;
      if (r < TOL || sw * r < TOL) continue;
      if (Math.abs(sw - Math.PI * 2) < 1e-9) { if (arcEnt(c, r, a0, a0 + Math.PI) && arcEnt(c, r, a0 + Math.PI, a0 + Math.PI * 2)) circles++; continue; }
      if (arcEnt(c, r, a0, a0 + sw)) arcs++;
    }
  }
  return { lines, arcs, circles };
}
