"""The made-up TS 82 class that progress.html opens with, in Canvas's own export formats, plus the right answers worked
out here, separately from the page's code (tests/test_progress_page.py compares them).

    python3 make_progress_sample.py        writes progress-sample.json

  files     what the page loads: the gradebook export, the Learning Mastery export, and rubric downloads for the
            three bench practicals and the Final Portfolio
  more      the Unit 1 and Unit 4 rubric downloads (the tests drop them to make every report exact), and an edge
            gradebook (Canvas weighting Practice at 0%, the empty copy of Week 1 not excused)
  expected  per student: the grade if nothing else is turned in, the gate, the letter to enter, the work with no
            score, and the fewest pieces for each target (found by trying every set, not the page's greedy pick)

Every name is invented. The class is as of Fri Dec 11, 2026, the last day work counted in fall 2026: the Final
Portfolio was due Wed Dec 9, so the gate is judged, and anything with no score is still accepted today."""
import json, os, random, csv, io, itertools

HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, 'course-map.json')))
ASOF, LAST = '2026-12-11', '2026-12-11'
CUTS = [('A', 93), ('A-', 90), ('B+', 87), ('B', 83), ('B-', 80), ('C+', 77), ('C', 73), ('C-', 70), ('D+', 67), ('D', 60), ('F', 0)]
CAP, GATE = 'C-', 3
SLOS = [o['code'] for o in M['outcomes']]
OUT = {o['code']: o for o in M['outcomes']}

# The gradebook as the live course had it on Dec 4: the Week 7 and 8 Uploads renamed, a second published copy of the
# Week 1 and Week 3 Uploads, the eleven WAMAP practice sets in a 0% group, and the unpublished pieces left out.
RENAME = {'Week 7 Upload - First Proofs': 'Week 7 Upload - Checking for parallel',
          'Week 8 Upload - Congruence Proof and Bracket Sketch': 'Week 8 Upload - Proofs, Ramp and Triangles'}
ITEMS = [dict(i, col=RENAME.get(i['title'], i['title'])) for i in M['items'] if i['published']]
BYT = {i['title']: i for i in ITEMS}
COPIES = {'Week 1 Upload - Measurement Log': 561, 'Week 3 Upload - Construction Plate': 563}
PRACTICE = [f'Week {n} Practice: {t}' for n, t in enumerate(['Precision, Estimation and the Shop', 'Constructions by Hand',
    'Constructions Become Cut Files', 'Transformations You Can Touch', 'Congruence and Symmetry', 'Cut the Pattern - Kerf and Tolerance',
    'Angles, Parallels and the Square Jig', 'Triangle Rigidity and the Congruence Criteria', 'Polygons, Volume and the Proposal',
    'Build and Test', 'Revision, Presentation, Portfolio'], 1)]
NOTCOUNTED = 'WAMAP practice scores (not counted)'
WEIGHTS = {'Weekly Deliverables': 40, 'Portfolio Checkpoints': 50, 'Practice (WAMAP)': 10, NOTCOUNTED: 0}

# (name, Canvas id, base level, special)
PEOPLE = [
    ('Avila, Rosa', 2201, 3.9, ''),
    ('Bergstrom, Kai', 2202, 3.6, ''),
    ('Castillo, Dani', 2203, 3.4, ''),
    ('Delgado, Marisol', 2204, 3.8, 'fp-slo6'),        # high grade, Final Portfolio SLO 6 at 2: capped at C-
    ('Eze, Tobi', 2205, 3.0, ''),
    ('Fontaine, Lucie', 2206, 3.0, 'fp-slo3'),         # SLO 3 at 2
    ('Gutierrez, Ana', 2207, 2.4, 'fp-low'),           # several below 3 and already below C-: stays
    ('Hale, Jordan', 2208, 3.3, 'fp-blank9'),          # SLO 9 row not clicked on the Final Portfolio: check first
    ('Ibarra, Luis', 2209, 3.5, 'unposted'),           # Bench Practical 3 regraded, not posted yet
    ('Jensen, Mae', 2210, 3.2, 'ex'),                  # Week 5 Upload excused
    ('Kowalski, Theo', 2211, 2.3, 'nofp'),             # no Final Portfolio, Week 9 to 11 missing
    ('Lopez, Sam', 2212, 3.85, ''),
    ('Moreno, Ivy', 2213, 3.0, 'miss9'),               # Week 9 Upload missing
    ('Nguyen, Bao', 2214, 3.45, ''),
    ("O'Brien, Kate", 2215, 3.3, 'copyb'),             # her Week 1 work is in the second copy
]


def kind(t):
    t = t.lower()
    if t.startswith('introduce') or t.startswith('wamap setup'): return 'done'
    if t.startswith('wamap practice'): return 'teacher'
    if t.startswith('bench practical'): return 'paper'
    if t.startswith('unit 4'): return 'fromwork'
    if t.startswith('final portfolio'): return 'final'
    return 'upload'


def truth():
    """T[sid][title] = list of rubric levels (one per row) or a score; None = no score; 'EX' = excused."""
    rng = random.Random(8282)
    T = {}
    for name, sid, base, sp in PEOPLE:
        t = {}
        for it in ITEMS:
            k = kind(it['title'])
            if k == 'done': t[it['title']] = it['points']; continue
            if k == 'teacher': t[it['title']] = 20.0 if base >= 2.9 else 14.0; continue
            lv = [max(1, min(4, int(round(rng.gauss(base, 0.5))))) for _ in it['rows']]
            if k == 'final':
                lv = [max(3, x) if base >= 2.9 else x for x in lv]
                for j, r in enumerate(it['rows']):
                    if sp == 'fp-slo6' and r['o'] == 'SLO6': lv[j] = 2
                    if sp == 'fp-slo3' and r['o'] == 'SLO3': lv[j] = 2
                    if sp == 'fp-low' and r['o'] in ('SLO2', 'SLO3', 'SLO6', 'SLO9'): lv[j] = 2
                    if sp == 'fp-blank9' and r['o'] == 'SLO9': lv[j] = None
            t[it['title']] = lv
        if sp == 'ex': t['Week 5 Upload - Symmetry and Tile Design'] = 'EX'
        if sp == 'nofp':
            for x in ['Final Portfolio', 'Week 9 Upload - Design Proposal', 'Week 11 Upload - Final Artifact and Presentation', 'Unit 4 Checkpoint - Design and Build']: t[x] = None
        if sp == 'miss9': t['Week 9 Upload - Design Proposal'] = None
        if sp == 'unposted': t['Bench Practical 3 - Argument'] = [4, 4, 4]   # regraded from 9 to 12, not posted yet
        T[sid] = t
    return T


def score(v):
    if v is None or v == 'EX': return v
    if isinstance(v, list): return float(sum(x for x in v if x is not None))
    return float(v)


def letter(p):
    p = round(p + 1e-9, 2)
    return next(L for L, c in CUTS if p >= c)


def cut(L): return dict(CUTS)[L]
def worse(a, b): o = [c[0] for c in CUTS]; return a if o.index(a) > o.index(b) else b


def pct(scores, weights):
    """Canvas's final score: no score counts 0, excused leaves the item out, empty groups drop out."""
    tw = s = 0.0
    for g, w in weights.items():
        its = [it for it in ITEMS if it['group'] == g and scores.get(it['title']) != 'EX']
        poss = sum(it['points'] for it in its)
        if not poss or not w: continue
        got = sum(scores.get(it['title']) or 0 for it in its)
        tw += w; s += w * got / poss
    return 100 * s / tw if tw else 0.0


def gate(sid, T):
    lv = T[sid]['Final Portfolio']
    if lv is None: return 'nofp', []
    byo = {r['o']: lv[j] for j, r in enumerate(BYT['Final Portfolio']['rows']) if r['o']}
    blank = [o for o in SLOS if byo[o] is None]
    short = [o for o in SLOS if byo[o] is not None and byo[o] < GATE]
    return ('short' if short else 'blank' if blank else 'met'), (short or blank)


def candidates(sid, T, level):
    """What could still raise the grade on the last day: anything with no score (it's all still accepted), and
    uploads below the level, revised. Returns [(title, new score)]."""
    c = []
    for it in ITEMS:
        v, k = T[sid][it['title']], kind(it['title'])
        if v == 'EX' or k == 'teacher': continue
        full = it['points'] if k == 'done' else it['points'] * level / 4
        if v is None: c.append((it['title'], full))
        elif k == 'upload' and score(v) < full - 1e-9: c.append((it['title'], full))
    return c


def fewest(sid, T, target, level):
    """Fewest pieces for the target letter, by trying every set: smallest size first."""
    base = {it['title']: score(T[sid][it['title']]) for it in ITEMS}
    g, _ = gate(sid, T)
    need_gate = cut(target) > cut(CAP) and g != 'met'
    if need_gate and g == 'blank': return 'teacher'   # a Final Portfolio row isn't scored: yours to do first
    forced = []
    if need_gate:   # a blank row is yours to score, not the student's to fix: no step for it
        if g == 'nofp': forced = [('Final Portfolio', BYT['Final Portfolio']['points'] * level / 4)]
        elif g == 'short':   # revise the Final Portfolio: every outcome row below the level comes up to it
            lv = T[sid]['Final Portfolio']; rows = BYT['Final Portfolio']['rows']
            forced = [('Final Portfolio', float(sum(max(x, level) if r['o'] else x for x, r in zip(lv, rows))))]
    C = [x for x in candidates(sid, T, level) if not any(x[0] == f[0] for f in forced)]
    def ok(chosen):
        s = dict(base)
        for t, v in forced + list(chosen):
            if v is not None: s[t] = v
        return round(pct(s, WEIGHTS) + 1e-9, 2) >= cut(target)
    for k in range(len(C) + 1):
        for ch in itertools.combinations(C, k):
            if ok(ch): return len(forced) + k
    return None


def expected(T):
    E = {}
    for name, sid, base, sp in PEOPLE:
        s = {it['title']: score(T[sid][it['title']]) for it in ITEMS}
        p = pct(s, WEIGHTS); L = letter(p)
        g, which = gate(sid, T)
        sug = worse(L, CAP) if g in ('short', 'nofp') else L
        nos = [it['col'] for it in ITEMS if T[sid][it['title']] is None and kind(it['title']) != 'teacher' and it['day'] < ASOF]
        plans = {}
        for tgt in ['C', 'B', 'A']:
            n3 = fewest(sid, T, tgt, 3)
            plans[tgt] = n3 if n3 is not None else ('4:' + str(fewest(sid, T, tgt, 4)))
            if 'teacher' in str(plans[tgt]): plans[tgt] = 'teacher'
        E[str(sid)] = {'name': name, 'pct': round(p, 2), 'letter': L, 'gate': g, 'gateWhich': which, 'suggest': sug,
                       'noScore': nos, 'plans': plans}
    return E


def copy_value(sid, t, T):
    """The second copy: empty and excused for everyone, except Kate O'Brien's Week 1 (her work is in it)."""
    if sid == 2215 and t.startswith('Week 1 Upload'): return score(T[sid]['Week 1 Upload - Measurement Log'])
    return 'EX'


def practice_score(sid, t):
    n = int(t.split()[1]); rng = random.Random(sid * 31 + n)
    return None if rng.random() < 0.25 else float(rng.choice([18, 16, 15, 12, 18]))


def csv_text(rows):
    b = io.StringIO(); csv.writer(b, lineterminator='\r\n').writerows(rows); return b.getvalue()


def gradebook(T, edge=False):
    cols = []
    for k, it in enumerate(ITEMS):
        cols.append((f"{it['col']} ({70000 + k})", it['points'], ('main', it['title'])))
        if it['title'] in COPIES: cols.append((f"{it['col']} ({COPIES[it['title']]})", it['points'], ('copy', it['title'])))
    cols += [(f'{t} ({70100 + n})', 18.0, ('practice', t)) for n, t in enumerate(PRACTICE)]
    gnames = list(WEIGHTS)
    head = ['Student', 'ID', 'SIS User ID', 'SIS Login ID', 'Section'] + [c[0] for c in cols]
    for g in gnames: head += [f'{g} Current Score', f'{g} Unposted Current Score', f'{g} Final Score', f'{g} Unposted Final Score']
    head += ['Current Score', 'Unposted Current Score', 'Final Score', 'Unposted Final Score', 'Current Grade', 'Unposted Current Grade', 'Final Grade', 'Unposted Final Grade']
    rows = [head, ['    Points Possible', '', '', '', ''] + [f'{c[1]:.2f}' for c in cols] + ['(read only)'] * (len(head) - 5 - len(cols))]
    W = dict(WEIGHTS)
    if edge: W['Practice (WAMAP)'] = 0
    for name, sid, *_ in PEOPLE:
        r = [name, str(sid), f'S{sid}', f'{sid}', 'TS 82 Fall 2026']
        for _, _, (k, t) in cols:
            if k == 'main':
                v = score(T[sid][t])
                if sid == 2215 and t.startswith('Week 1 Upload'): v = 'EX'          # her work is in the copy
                if sid == 2209 and t.startswith('Bench Practical 3'): v = 12.0   # regraded; the export shows it
            elif k == 'copy':
                v = copy_value(sid, t, T)
                if edge and sid != 2215: v = None                            # the edge file: copies not excused
            else: v = practice_score(sid, t)
            r.append('' if v is None else 'EX' if v == 'EX' else f'{v:.2f}')
        gp, fp = canvas_scores(sid, T, W, posted=True, edge=edge)
        gu, fu = canvas_scores(sid, T, W, posted=False, edge=edge)
        for g in gnames: r += [fmt(gp[g]), fmt(gu[g]), fmt(gp[g]), fmt(gu[g])]
        r += [fmt(fp), fmt(fu), fmt(fp), fmt(fu), letter(fp), letter(fu), letter(fp), letter(fu)]
        rows.append(r)
    rows.append(['Student, Test', '9999', '', '', 'TS 82 Fall 2026'] + [''] * (len(head) - 5))
    return csv_text(rows)


def fmt(v): return '' if v is None else f'{v:.2f}'


def canvas_scores(sid, T, W, posted, edge):
    """Canvas's group and total scores, counting every column the way Canvas does (Current and Final are the same
    here except for blanks; the sample writes the Final ones in both, as a class at the end of the quarter would)."""
    vals = {}
    for it in ITEMS:
        v = score(T[sid][it['title']])
        if sid == 2215 and it['title'].startswith('Week 1 Upload'): v = 'EX'
        if sid == 2209 and it['title'].startswith('Bench Practical 3'): v = 9.0 if posted else 12.0
        vals[('main', it['title'])] = (it['group'], it['points'], v)
        if it['title'] in COPIES:
            cv = copy_value(sid, it['title'], T)
            if edge and sid != 2215: cv = None
            vals[('copy', it['title'])] = (it['group'], it['points'], cv)
    for t in PRACTICE: vals[('p', t)] = (NOTCOUNTED, 18.0, practice_score(sid, t))
    G = {}; tw = tot = 0.0
    for g, w in W.items():
        got = poss = 0.0
        for (grp, pts, v) in vals.values():
            if grp != g or v == 'EX': continue
            poss += pts; got += v or 0
        G[g] = 100 * got / poss if poss else None
        if poss and w: tw += w; tot += w * got / poss
    return G, 100 * tot / tw


def mastery(T):
    head = ['Student name', 'Student ID', 'Student SIS ID']
    for o in M['outcomes']: head += [f"{o['title']} result", f"{o['title']} mastery points"]
    rows = [head]
    for name, sid, *_ in PEOPLE:
        first, last = name.split(', ')[1], name.split(', ')[0]
        r = [f'{first} {last}', str(sid), f'S{sid}']
        for o in M['outcomes']:   # "latest": the most recent assignment that scored this outcome
            v = None
            for it in sorted(ITEMS, key=lambda i: i['day']):
                lv = T[sid][it['title']]
                if not isinstance(lv, list): continue
                for j, row in enumerate(it['rows']):
                    if row['o'] == o['code'] and lv[j] is not None: v = lv[j]
            r += ['' if v is None else f'{v:.1f}', '3.0']
        rows.append(r)
    return csv_text(rows)


def rubric(T, title):
    it = BYT[title]
    head = ['Student Name', 'Student ID']
    for r in it['rows']: head += [f"{r['desc']} - Rating", f"{r['desc']} - Points", f"{r['desc']} - Comments"]
    names = {1: 'Beginning', 2: 'Developing', 3: 'Proficient', 4: 'Independent'}
    out = [head]
    for name, sid, *_ in PEOPLE:
        lv = T[sid][title]
        row = [name, str(sid)]
        for j, r in enumerate(it['rows']):
            if isinstance(lv, list) and lv[j] is not None: row += [names[lv[j]], f"{lv[j] / 4 * r['pts']:.1f}", '']
            else: row += ['', '', '']
        out.append(row)
    return csv_text(out)


if __name__ == '__main__':
    T = truth()
    fname = lambda t: t.replace(':', '') + ' Rubric Assessments.csv'
    shown = ['Bench Practical 1 - Layout', 'Bench Practical 2 - Fit', 'Bench Practical 3 - Argument', 'Final Portfolio']
    files = [{'name': 'Grades-TS82_Fall2026.csv', 'text': gradebook(T)},
             {'name': 'TS82_Fall2026-learning_mastery.csv', 'text': mastery(T)}] + [{'name': fname(t), 'text': rubric(T, t)} for t in shown]
    more = [{'name': fname(t), 'text': rubric(T, t)} for t in ['Unit 1 Checkpoint - Layout', 'Unit 4 Checkpoint - Design and Build']]
    edge = {'name': 'Grades-edge.csv', 'text': gradebook(T, edge=True)}
    E = expected(T)
    truthT = {str(sid): {k: v for k, v in T[sid].items()} for _, sid, *_ in PEOPLE}
    json.dump({'asof': ASOF, 'last': LAST, 'files': files, 'more': more, 'edge': edge, 'expected': E, 'truth': truthT,
               'weights': WEIGHTS}, open(os.path.join(HERE, 'progress-sample.json'), 'w'), ensure_ascii=False)
    print(f'progress-sample.json: {len(PEOPLE)} students, {len(files)} files, {len(more)} more rubric files')
    for sid, e in E.items():
        print(f"  {e['name']:<18} {e['pct']:6.2f} {e['letter']:<3} gate {e['gate']:<6} {','.join(e['gateWhich']):<22} enter {e['suggest']:<3} no score {len(e['noScore'])}  plans {e['plans']}")
