"""Headless Chrome checks for progress.html (Class progress).

    BASE=http://localhost:8765/ AXE=path/to/axe.min.js IMSCC=path/to/export.imscc python3 faculty/source/tests/test_progress_page.py

BASE defaults to the repo served at http://localhost:8765/ (python3 -m http.server 8765 from the repo root); a
file:///path/to/repo/ address works too. AXE and IMSCC are optional.

What it checks: every student in the made-up class against the answers make_progress_sample.py worked out on its own
(grade, letter, gate, letter to enter, work with no score, and the fewest pieces for C, B and A, found there by trying
every set); the counts and the override list; the extra rubric downloads making every level exact; a typed level;
the Final Portfolio read from Learning Mastery, and from the totals alone, never giving a wrong gate; Canvas weighting
Practice at 0% read back from its own totals, and the duplicate copies that make Canvas's totals lower; a course export
read in the browser the same as make_course_map.py; the messages, the mail-merge file and the Canvas link; the grid and
its class totals; the tabs by keyboard; printing; nothing sent anywhere but the font server; axe-core on every tab."""
import os, sys, asyncio, json, csv, io, re
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
REPO = os.path.dirname(os.path.dirname(HERE.rstrip('/'))) + '/'
BASE = os.environ.get('BASE', 'http://localhost:8765/')
URL = BASE + 'faculty/progress.html'
SAMPLE = json.load(open(HERE + 'progress-sample.json'))
E = SAMPLE['expected']
sys.path.insert(0, HERE)
from make_course_map import read as read_course
from playwright.async_api import async_playwright

STATE = '''() => { const P = window.TS82PROGRESS; return P.S.results.map(r => ({ id: r.st.key, name: r.st.name, pct: r.pct, letter: r.letter, gate: r.gate.status, which: r.gate.which,
  suggest: r.suggest, change: r.change, no: r.noScore.map(x => x.it.title), unsure: r.unsure.length, exact: r.exact,
  plans: Object.fromEntries(['C', 'B', 'A'].map(L => { const p = P.planFor(r, L); return [L, p.done ? 0 : p.ok ? (p.level === 4 ? '4:' + p.count : p.count) : p.why]; })) })); }'''
WANT_PLAN = lambda v: 'short' if str(v) == '4:None' else str(v)


async def drop(pg, files, asof=None):
    await pg.evaluate('''async (fs) => { await TS82PROGRESS.loadFiles(fs.map(f => new File([f.text], f.name))); }''', files)
    if asof:
        await pg.fill('#asof', asof); await pg.dispatch_event('#asof', 'change')
    await pg.wait_for_timeout(150)


async def main():
    fails = []
    def check(cond, msg):
        print(('PASS ' if cond else 'FAIL ') + msg)
        if not cond: fails.append(msg)
    axe = open(os.environ['AXE']).read() if os.environ.get('AXE') else None
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        ctx = await b.new_context(viewport={'width': 1366, 'height': 900}, accept_downloads=True)
        pg = await ctx.new_page()
        errs, reqs = [], []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('request', lambda r: reqs.append(r.url))
        await pg.add_init_script('window.print = () => { window.__printed = (window.__printed || 0) + 1; window.dispatchEvent(new Event("afterprint")); };')
        await pg.goto(URL); await pg.wait_for_timeout(1200)

        # ---- the made-up class against the worked answers
        got = await pg.evaluate(STATE)
        bad = []
        for x in got:
            e = E[x['id']]
            if abs(x['pct'] - e['pct']) > 0.006 or x['letter'] != e['letter'] or x['gate'] != e['gate'] or x['suggest'] != e['suggest'] or sorted(x['no']) != sorted(e['noScore']) or any(str(x['plans'][L]) != WANT_PLAN(e['plans'][L]) for L in 'CBA'):
                bad.append((x, e))
        for x, e in bad: print('  ', x, '\n  expected', e)
        check(len(got) == 15 and not bad, f'all 15 made-up students match the worked answers (grade, letter, gate, letter to enter, no score, fewest pieces for C, B, A): {15 - len(bad)} of 15')
        counts = await pg.eval_on_selector_all('#counts .count b', 'els => els.map(e => +e.textContent)')
        check(counts == [15, 4, 2, 2], f'counts {counts} == [15, 4, 2, 2]')
        ovr = await pg.eval_on_selector_all('#ovr li', 'els => els.map(e => e.textContent.replace(/\\s+/g, " ").trim())')
        check(len(ovr) == 2 and 'Delgado' in ovr[0] and 'A → C-' in ovr[0] and 'SLO 6' in ovr[0] and 'Fontaine' in ovr[1] and 'C+ → C-' in ovr[1], f'override list: {ovr}')
        chk = await pg.text_content('#ovr .unc')
        check('Hale' in (chk or '') and 'SLO 9' in chk, f'check first: {chk}')
        alerts = await pg.eval_on_selector_all('#alerts li b', 'els => els.map(e => e.textContent)')
        check(any('not posted' in a for a in alerts) and any('in the gradebook twice' in a for a in alerts) and any('Download rubric scores for 2' in a for a in alerts) and any("isn't scored" in a for a in alerts) and not any('Canvas weights' in a for a in alerts) and not any('differs' in a for a in alerts), f'alerts: {alerts}')
        w = await pg.evaluate('() => TS82PROGRESS.S.inferred')
        check(w == {'Weekly Deliverables': 40, 'Portfolio Checkpoints': 50, 'Practice (WAMAP)': 10, 'WAMAP practice scores (not counted)': 0}, f'weights read back from Canvas\'s totals: {w}')
        cells = await pg.eval_on_selector_all('#tbl .strip', 'els => els.map(e => e.children.length)')
        check(len(cells) == 15 and set(cells) == {9}, 'nine outcome cells for every student')

        # ---- the report: Delgado's plan, typed level for Hale
        await pg.click('[data-open="2204"]'); await pg.wait_for_timeout(200)
        rep = await pg.text_content('#one .report')
        check('To earn A' in rep and 'Revise it so SLO 6 reaches Proficient' in rep and 'A (93% or more)' in rep, 'Delgado: the next letter up is A, by fixing SLO 6 on the Final Portfolio')
        txt = await pg.evaluate("() => TS82PROGRESS.reportText(TS82PROGRESS.S.results.find(r => r.st.key === '2204'))")
        check('C- at most until the mastery gate is met' in txt and 'SLO 6' in txt, 'report text says why the grade is capped')
        await pg.click('[data-open="2208"]'); await pg.wait_for_timeout(200)
        await pg.select_option('#one [data-ty="SLO9"]', '3'); await pg.wait_for_timeout(200)
        h = await pg.evaluate("() => { const r = TS82PROGRESS.S.results.find(r => r.st.key === '2208'); return [r.gate.status, r.suggest, TS82PROGRESS.planFor(r, 'B').done]; }")
        check(h == ['met', 'B', True], f'typing SLO 9 = 3 for Hale: gate met, B, already at B: {h}')
        await pg.select_option('#one [data-ty="SLO9"]', '2'); await pg.wait_for_timeout(200)
        h = await pg.evaluate("() => { const r = TS82PROGRESS.S.results.find(r => r.st.key === '2208'); return [r.gate.status, r.suggest, r.change]; }")
        check(h == ['short', 'C-', True], f'typing SLO 9 = 2 for Hale: gate short, C-, override: {h}')
        await pg.select_option('#one [data-ty="SLO9"]', ''); await pg.wait_for_timeout(200)
        h = await pg.evaluate("() => TS82PROGRESS.S.results.find(r => r.st.key === '2208').gate.status")
        check(h == 'blank', f'back to the files: {h}')
        await pg.click('#close1')

        # ---- every rubric download in: exact
        await drop(pg, SAMPLE['files'] + SAMPLE['more'], '2026-12-11')
        st = await pg.evaluate(STATE)
        check(all(x['exact'] and x['unsure'] == 0 for x in st), 'with the Unit 1 and Unit 4 downloads every level is exact')
        alerts = await pg.eval_on_selector_all('#alerts li b', 'els => els.map(e => e.textContent)')
        check(any('Every level that matters is exact' in a for a in alerts), 'and the page says so')
        same = all(abs(x['pct'] - E[x['id']]['pct']) < 0.006 and x['gate'] == E[x['id']]['gate'] and x['suggest'] == E[x['id']]['suggest'] for x in st)
        check(same, 'dropping the files by hand gives the same grades, gates and letters')

        # ---- the Final Portfolio from Learning Mastery, then from the totals alone: never a wrong gate
        no_fp = [f for f in SAMPLE['files'] if not f['name'].startswith('Final Portfolio')]
        await pg.click('#clearAll'); await drop(pg, no_fp + SAMPLE['more'], '2026-12-11')
        st = await pg.evaluate(STATE)
        wrong = [(x['name'], x['gate'], E[x['id']]['gate']) for x in st if x['gate'] not in (E[x['id']]['gate'], 'unsure') and x['id'] != '2208']
        settled = sum(1 for x in st if x['gate'] == E[x['id']]['gate'])
        check(not wrong, f'Final Portfolio rows from Learning Mastery: never a wrong gate ({settled} of 15 settled; the rest "unsure", since Unit 4 or a practical could have given the same level): {wrong}')
        await pg.click('#clearAll'); await drop(pg, [f for f in no_fp if 'mastery' not in f['name']], '2026-12-11')
        st = await pg.evaluate(STATE)
        wrong = [(x['name'], x['gate'], E[x['id']]['gate']) for x in st if x['gate'] not in (E[x['id']]['gate'], 'unsure') and not (E[x['id']]['gate'] == 'blank' and x['gate'] in ('met', 'unsure', 'short'))]
        check(not wrong, f'from the totals alone a gate is right or "unsure", never wrong: {wrong}')
        alerts = await pg.eval_on_selector_all('#alerts li', 'els => els.map(e => e.className + " " + e.textContent)')
        check(any(a.startswith('bad') and 'Final Portfolio' in a and 'Download rubric scores' in a for a in alerts), 'and it asks for the Final Portfolio rubric download first')

        # ---- the edge gradebook: Practice weighted 0% in Canvas, empty copies not excused
        await pg.click('#clearAll'); await drop(pg, [SAMPLE['edge']] + SAMPLE['files'][1:], '2026-12-11')
        w = await pg.evaluate('() => TS82PROGRESS.S.inferred')
        check(w is not None and w.get('Practice (WAMAP)') == 0 and w.get('Weekly Deliverables') == 40 and w.get('Portfolio Checkpoints') == 50, f'Canvas at 40 / 50 / 0 read back from its totals: {w}')
        alerts = await pg.eval_on_selector_all('#alerts li', 'els => els.map(e => e.className + " " + e.textContent)')
        check(any(a.startswith('bad') and 'Practice (WAMAP) at 0%' in a for a in alerts), 'alert: Canvas weights Practice at 0%, design 10%')
        dup = [a for a in alerts if 'in the gradebook twice' in a]
        check(dup and dup[0].startswith('warn') and 'lower in Canvas' in dup[0], 'alert: the empty copies make Canvas\'s totals lower')
        await pg.click('details.set summary'); await pg.select_option('#wMode', 'design'); await pg.wait_for_timeout(200)
        st = await pg.evaluate(STATE)
        check(all(abs(x['pct'] - E[x['id']]['pct']) < 0.006 for x in st), 'Settings, the weights as designed: every grade matches the worked answer again')
        await pg.select_option('#wMode', 'canvas'); await pg.wait_for_timeout(100)

        # ---- a course export read in the browser, the same as make_course_map.py
        imscc = os.environ.get('IMSCC')
        if imscc:
            want = read_course(imscc)
            import base64
            b64 = base64.b64encode(open(imscc, 'rb').read()).decode()
            gotmap = await pg.evaluate('''async (b64) => { const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0)); return await TS82PROGRESS.readCourse(bin.buffer, 'x.imscc'); }''', b64)
            def slim(m): return {'groups': [(g['name'], g['weight']) for g in m['groups']], 'outcomes': [(o['code'], o['name'], o['calc']) for o in m['outcomes']],
                                 'items': sorted((i['title'], i['points'], i['group'], i['day'], i['published'], i.get('paper'), tuple((r['o'], r['pts']) for r in i['rows'])) for i in m['items'])}
            check(slim(gotmap) == slim(want), f'course export read in the browser = make_course_map.py ({len(want["items"])} assignments, {len(want["outcomes"])} outcomes)')
        else:
            print('SKIP course export (set IMSCC)')

        # ---- messages
        await pg.click('#useSample'); await pg.wait_for_timeout(400)
        await pg.click('#tab-messages'); await pg.wait_for_timeout(200)
        m = await pg.evaluate("() => TS82PROGRESS.messageFor(TS82PROGRESS.S.results.find(r => r.st.key === '2211'))")
        check(all(t.split(' - ')[0] in m['body'] for t in E['2211']['noScore']) and 'To earn C' in m['body'] and 'at Independent (4)' in m['body'] and 'No Final Portfolio' not in m['subject'], 'Kowalski\'s message lists his four pieces with no score and the plan for C')
        m = await pg.evaluate("() => TS82PROGRESS.messageFor(TS82PROGRESS.S.results.find(r => r.st.key === '2201'))")
        check('Nothing is missing' in m['body'] and "You're at A now" in m['body'] and m['subject'] == 'TS 82: where you stand, Fri, Dec 11', 'Avila\'s message: nothing missing, at A')
        await pg.click('#mFinal'); await pg.wait_for_timeout(200)
        m = await pg.evaluate("() => TS82PROGRESS.messageFor(TS82PROGRESS.S.results.find(r => r.st.key === '2204'))")
        check('Your final grade is C-.' in m['body'] and 'SLO 6' in m['body'], 'final-grade message: Delgado C- with SLO 6 named')
        await pg.fill('#mBody', 'Hi {first name}, {nonsense}'); await pg.wait_for_timeout(300)
        un = await pg.text_content('#mUnknown')
        check('{nonsense}' in un, 'an unknown field is flagged')
        await pg.click('#mReset'); await pg.wait_for_timeout(100)
        await pg.click('#mWho [data-w="gate"]'); await pg.wait_for_timeout(100)
        n = await pg.evaluate('() => TS82PROGRESS.msgList().map(r => r.st.key).sort()')
        check(n == ['2204', '2206', '2207', '2208', '2211'], f'"Gate not met" picks the five without a met gate: {n}')
        await pg.click('#mWho [data-w="all"]')
        async with pg.expect_download() as dl:
            await pg.click('#mCSV')
        rows = list(csv.reader(io.StringIO(open(await (await dl.value).path(), encoding='utf-8-sig').read())))
        check(len(rows) == 16 and rows[0][:3] == ['First name', 'Name', 'Email'] and rows[1][1] == 'Rosa Avila', f'mail-merge file: {len(rows) - 1} messages')
        link = await pg.evaluate("() => { TS82PROGRESS.MSET.canvas = 'https://everettcc.instructure.com/courses/123456'; return TS82PROGRESS.canvasLink(TS82PROGRESS.S.results[0]); }")
        check(link.startswith('https://everettcc.instructure.com/conversations?context_id=course_123456&user_id=2201&user_name=Rosa%20Avila'), f'Canvas message link: {link[:90]}')
        await pg.evaluate("() => { TS82PROGRESS.MSET.canvas = ''; }")
        dis = await pg.evaluate("() => document.querySelector('#mCanvasGo').disabled")
        check(dis, 'sending is off for the made-up class')

        # ---- the grid
        await pg.click('#tab-grid'); await pg.wait_for_timeout(200)
        nbox = await pg.eval_on_selector_all('#grid tbody .gc', 'els => els.length')
        check(nbox == 15 * 9, f'grid by outcome: {nbox} boxes')
        stats = await pg.evaluate('() => TS82PROGRESS.classStats().map(s => [s.ok, s.none])')
        truth = SAMPLE['truth']; fprows = [r for r in json.load(open(HERE + 'course-map.json'))['items'] if r['title'] == 'Final Portfolio'][0]['rows']
        want = []
        for k, r in enumerate([x for x in fprows if x['o']]):
            j = fprows.index(r)
            want.append(sum(1 for s in truth.values() if isinstance(s['Final Portfolio'], list) and s['Final Portfolio'][j] is not None and s['Final Portfolio'][j] >= 3))
        # Kowalski has no Final Portfolio: his latest work counts in the totals, so compare only the portfolio part
        fp_ok = await pg.evaluate('''() => { const R = TS82PROGRESS.S.results; return R[0].R.map((_, i) => R.filter(r => r.R[i].show && r.R[i].show.src === 'fp' && r.R[i].show.lo >= 3).length); }''')
        check(fp_ok == want, f'class totals: Final Portfolio rows at 3 or better per outcome {fp_ok} == {want}')
        await pg.click('#gwrap .gc[data-gk="2211"][data-gi="SLO1"]'); await pg.wait_for_timeout(100)
        det = await pg.text_content('#gdetail')
        check('Kowalski' in det and 'No Final Portfolio score yet' in det and 'Bench Practical 3' in det, 'clicking a box shows the evidence behind it')
        async with pg.expect_download() as dl:
            await pg.click('#gCSV')
        rows = list(csv.reader(io.StringIO(open(await (await dl.value).path(), encoding='utf-8-sig').read())))
        check(len(rows) == 1 + 15 + 3 and rows[-3][0].startswith('Class: at 3'), f'grid download: {len(rows)} rows with the class totals')
        await pg.click('.seg [data-gm="a"]'); await pg.wait_for_timeout(100)
        cols = await pg.eval_on_selector_all('#grid thead th', 'els => els.length')
        await pg.check('#gAll'); await pg.wait_for_timeout(100)
        cols2 = await pg.eval_on_selector_all('#grid thead th', 'els => els.length')
        check(cols == 2 + 6 and cols2 > cols, f'by assignment: 6 tied to outcomes ({cols - 2}), more with uploads ({cols2 - 2})')

        # ---- tabs by keyboard, printing, the as-of date
        await pg.focus('#tab-grid'); await pg.keyboard.press('ArrowRight'); await pg.wait_for_timeout(100)
        sel = await pg.evaluate("() => document.activeElement.id + ' ' + document.querySelector('#view-reports').hidden")
        check(sel == 'tab-reports false', f'ArrowRight from the last tab goes to Reports: {sel}')
        await pg.click('#printAll'); await pg.wait_for_timeout(100)
        printed = await pg.evaluate('() => window.__printed || 0')
        check(printed == 1, 'Print every report prints')
        await pg.fill('#asof', '2026-11-25'); await pg.dispatch_event('#asof', 'change'); await pg.wait_for_timeout(200)
        hid = await pg.evaluate("() => [document.querySelector('#ovr').hidden, document.querySelectorAll('#counts .count')[3].textContent]")
        check(hid[0] and 'not through the gate' in hid[1], f'before the Final Portfolio is due there is no override list: {hid}')
        await pg.fill('#asof', '2026-12-14'); await pg.dispatch_event('#asof', 'change'); await pg.wait_for_timeout(200)
        k = await pg.evaluate("() => { const r = TS82PROGRESS.S.results.find(r => r.st.key === '2211'); return [r.noScore.filter(x => x.open).length, TS82PROGRESS.planFor(r, 'C').why]; }")
        check(k == [0, 'closed'], f'after the last day: nothing still accepted, the gate closed for Kowalski: {k}')
        await pg.fill('#asof', '2026-12-11'); await pg.dispatch_event('#asof', 'change')

        # ---- accessibility
        if axe:
            for tab in ['reports', 'messages', 'grid']:
                await pg.click(f'#tab-{tab}'); await pg.wait_for_timeout(150)
                if tab == 'reports': await pg.click('[data-open="2204"]'); await pg.wait_for_timeout(150)
                if tab == 'grid': await pg.click('#gwrap .gc'); await pg.wait_for_timeout(100)
                await pg.add_script_tag(content=axe)
                v = await pg.evaluate("async () => (await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] })).violations.map(v => v.id + ' (' + v.impact + ') ' + v.nodes.length + ': ' + v.nodes[0].target.join(' '))")
                check(not v, f'axe-core, {tab}: {v}')
        else:
            print('SKIP axe-core (set AXE)')

        other = [u for u in reqs if not u.startswith(BASE) and not re.match(r'https://fonts\.(googleapis|gstatic)\.com/', u) and not u.startswith('blob:') and not u.startswith('data:')]
        check(not other, f'nothing sent anywhere but the font server: {other[:3]}')
        check(not errs, f'no page errors: {errs[:3]}')
        await b.close()
    print(f'\n{"ALL PASS" if not fails else str(len(fails)) + " FAILED"}')
    sys.exit(1 if fails else 0)

asyncio.run(main())
