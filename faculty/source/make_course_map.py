"""Reads a Canvas course export (.imscc) and writes course-map.json for progress.html: the nine outcomes, the
assignment groups and their weights, and for every assignment its points, group, due day and rubric rows (with the
outcome each row is tied to). No student data is in an export.

    python3 make_course_map.py path/to/export.imscc [course-map.json] [--calendar]

--calendar fills in the fall 2026 course calendar's due days for assignments that have none in the export (the
course package we import has no dates; they're set in Canvas by hand). Use it only for the built-in map.

progress.html does the same reading in the browser when a newer export is dropped on it (readCourse in
progress.template.html); tests/test_progress_page.py checks the two agree."""
import sys, os, re, json, zipfile, datetime
import xml.etree.ElementTree as ET


def local(tag): return tag.rsplit('}', 1)[-1]
def child(el, name):
    for k in el:
        if local(k.tag) == name: return k
    return None
def kids(el, name): return [k for k in el if local(k.tag) == name] if el is not None else []
def txt(el, name):
    k = child(el, name) if el is not None else None
    return (k.text or '').strip() if k is not None and k.text else ''
def num(s, d=None):
    try: return float(s)
    except (TypeError, ValueError): return d


def code_name(title):
    """'SLO 1, Congruence through rigid motions' -> ('SLO1', 'Congruence through rigid motions')"""
    m = re.match(r'^\s*([A-Z]{2,4}\s*\d+(?:\.\d+)?)\s*[:,\-–]\s*(.+)$', title)
    if m: return re.sub(r'\s+', '', m.group(1)), m.group(2).strip()
    return title.strip(), title.strip()


def order_key(code):
    m = re.match(r'([A-Z]+)(\d+)(?:\.(\d+))?', code)
    if not m: return (9, 0, 0, code)
    return (1 if m.group(1) == 'CLO' else 0, int(m.group(2)), int(m.group(3) or 0), code)


def utc(s):
    if not s: return ''
    return s if s.endswith('Z') else s + 'Z'


def pacific_day(s):
    """The local (Pacific) calendar day of a UTC due time, for exports without all_day_date."""
    if not s: return ''
    d = datetime.datetime.fromisoformat(s.rstrip('Z'))
    y = d.year
    def nth_sunday(month, n):
        first = datetime.datetime(y, month, 1)
        return first + datetime.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))
    dst = nth_sunday(3, 2) + datetime.timedelta(hours=10) <= d < nth_sunday(11, 1) + datetime.timedelta(hours=9)
    return (d - datetime.timedelta(hours=7 if dst else 8)).date().isoformat()


# The fall 2026 calendar (Week 1's class was Fri Sep 25; uploads are due the Wednesday after their Friday). The
# exceptions are from the course: Week 7 and Unit 1 moved off Veterans Day to Thu Nov 12, the Week 8 Upload to the
# Mon Nov 23 catch-up day, and the final pieces to Wed Dec 9.
def friday(w): return datetime.date(2026, 9, 25) + datetime.timedelta(days=7 * (w - 1))
CAL = [
    (r'^introduce yourself', lambda m: datetime.date(2026, 9, 27)),
    (r'^wamap setup', lambda m: datetime.date(2026, 9, 30)),
    (r'^week\s*7\s*upload', lambda m: datetime.date(2026, 11, 12)),
    (r'^week\s*8\s*upload', lambda m: datetime.date(2026, 11, 23)),
    (r'^week\s*11\s*upload', lambda m: datetime.date(2026, 12, 9)),
    (r'^week\s*(\d+)\s*upload', lambda m: friday(int(m.group(1))) + datetime.timedelta(days=5)),
    (r'^bench practical\s*(\d+)', lambda m: friday({1: 3, 2: 6, 3: 9}[int(m.group(1))])),
    (r'^unit\s*1\s*checkpoint', lambda m: datetime.date(2026, 11, 12)),
    (r'^unit\s*2\s*checkpoint', lambda m: datetime.date(2026, 11, 30)),
    (r'^unit\s*3\s*checkpoint', lambda m: datetime.date(2026, 12, 7)),
    (r'^unit\s*4\s*checkpoint', lambda m: datetime.date(2026, 12, 9)),
    (r'^final portfolio', lambda m: datetime.date(2026, 12, 9)),
    (r'^wamap practice', lambda m: datetime.date(2026, 12, 9)),
]
# Pieces the live course no longer uses (Dec 4, 2026): unpublished, so a gradebook export leaves them out anyway.
RETIRED = [r'^week\s*10\s*upload', r'^unit\s*[23]\s*checkpoint']


def calendar_day(title):
    t = title.strip().lower()
    for pat, f in CAL:
        m = re.match(pat, t)
        if m: return f(m).isoformat()
    return ''


def read(path, calendar=False):
    z = zipfile.ZipFile(path)
    names = set(z.namelist())
    X = lambda n: ET.fromstring(z.read(n)) if n in names else None
    cs = X('course_settings/course_settings.xml')
    course = txt(cs, 'title') if cs is not None else ''
    weighting = txt(cs, 'group_weighting_scheme') if cs is not None else ''
    groups, gname = [], {}
    for g in kids(X('course_settings/assignment_groups.xml'), 'assignmentGroup'):
        gname[g.get('identifier')] = txt(g, 'title')
        groups.append({'name': txt(g, 'title'), 'weight': num(txt(g, 'group_weight'), 0), 'position': int(num(txt(g, 'position'), 0) or 0)})
    groups.sort(key=lambda g: g['position'])

    outcomes, oid2code = [], {}
    lo = X('course_settings/learning_outcomes.xml')
    for el in (lo.iter() if lo is not None else []):
        if local(el.tag) != 'learningOutcome': continue
        title = txt(el, 'title'); code, name = code_name(title)
        ratings = [[num(txt(r, 'points'), 0), txt(r, 'description')] for r in kids(child(el, 'ratings'), 'rating')]
        o = {'id': el.get('identifier'), 'code': code, 'name': name, 'title': title,
             'calc': txt(el, 'calculation_method') or 'highest', 'n': int(num(txt(el, 'calculation_int'), 0) or 0),
             'mastery': num(txt(el, 'mastery_points'), 3), 'max': num(txt(el, 'points_possible'), 4),
             'ratings': sorted(ratings, key=lambda r: -r[0])}
        outcomes.append(o); oid2code[o['id']] = code
    outcomes.sort(key=lambda o: order_key(o['code']))

    rubrics = {}
    rx = X('course_settings/rubrics.xml')
    for r in (list(rx) if rx is not None else []):
        rows = []
        for c in kids(child(r, 'criteria'), 'criterion'):
            rows.append({'o': oid2code.get(txt(c, 'learning_outcome_identifierref'), ''), 'pts': num(txt(c, 'points'), 0),
                         'desc': txt(c, 'description')})
        rubrics[r.get('identifier')] = rows

    items = []
    for n in sorted(names):
        if not n.endswith('/assignment_settings.xml'): continue
        a = ET.fromstring(z.read(n))
        ad = txt(a, 'due_at'); day = txt(a, 'all_day_date') or pacific_day(ad)
        title = txt(a, 'title')
        if not day and calendar: day = calendar_day(title)
        rid = txt(a, 'rubric_identifierref')
        published = txt(a, 'workflow_state') in ('published', 'active', '')
        if calendar: published = not any(re.match(p, title.lower()) for p in RETIRED)
        items.append({'id': a.get('identifier'), 'title': title, 'group': gname.get(txt(a, 'assignment_group_identifierref'), ''),
                      'due': utc(ad), 'day': day, 'points': num(txt(a, 'points_possible'), 0),
                      'published': published, 'omit': txt(a, 'omit_from_final_grade') == 'true',
                      'paper': 'on_paper' in txt(a, 'submission_types'),
                      'rows': [dict(x) for x in rubrics.get(rid, [])] if rid else []})
    items.sort(key=lambda i: (i['day'] or '9999', i['title']))
    stamp = max((z.getinfo(n).date_time for n in names if not n.endswith('/')), default=None)
    return {'course': course, 'source': os.path.basename(path),
            'exported': datetime.date(*stamp[:3]).isoformat() if stamp else '',
            'weighting': weighting or ('percent' if calendar else ''), 'groups': groups,
            'outcomes': outcomes, 'items': items}


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = args[0]
    out = args[1] if len(args) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'course-map.json')
    m = read(src, '--calendar' in sys.argv)
    json.dump(m, open(out, 'w'), indent=1, ensure_ascii=False)
    al = [i for i in m['items'] if any(r['o'] for r in i['rows'])]
    print(f"{out}: {len(m['outcomes'])} outcomes, {len(m['groups'])} groups, {len(m['items'])} assignments, "
          f"{len(al)} tied to outcomes, exported {m['exported']}")
