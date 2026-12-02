import os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'   # faculty/source/
REPO = os.path.dirname(os.path.dirname(HERE.rstrip('/'))) + '/'   # the repo root, served at http://localhost:8765/
import asyncio, json
from playwright.async_api import async_playwright
E=json.load(open(HERE+'sample.json'))['expected']
async def main():
    fails=[]
    def check(cond, msg):
        print(('PASS ' if cond else 'FAIL ')+msg)
        if not cond: fails.append(msg)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for scheme in ['light','dark']:
            ctx = await b.new_context(viewport={'width':1366,'height':900}, color_scheme=scheme, accept_downloads=True)
            pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
            reqs=[]; pg.on('request', lambda r: reqs.append(r.url))
            await pg.goto('http://localhost:8765/faculty/grades.html'); await pg.wait_for_timeout(800)
            await pg.screenshot(path=f'{HERE}grades-{scheme}.png', full_page=True)
            if scheme=='dark': await ctx.close(); continue
            counts = await pg.eval_on_selector_all('.count b','els=>els.map(e=>+e.textContent)')
            check(counts==[14,9,2,3], f'sample counts {counts} == [14,9,2,3]')
            res = await pg.evaluate("() => TS82GRADES.S.gb.students.map(st => { const j = TS82GRADES.judge(st); return [st.id, j.canvas, j.status, j.suggest, j.change, Math.round(j.score*100)/100, j.unpostedDiff]; })")
            ok=True
            for sid, canvas, status, sug, chg, score, upd in res:
                e=E[sid]
                if canvas!=e['letter'] or sug!=e['suggest'] or chg!=e['override'] or abs(score-e['final'])>0.005 or upd!=e['unpostedDiff'] or (status=='met')!=e['met']:
                    ok=False; print('  mismatch', sid, canvas, status, sug, chg, score, upd, e)
            check(ok, 'every sample student matches the independently computed answer (letter, gate, suggestion, override, unposted)')
            alerts = await pg.eval_on_selector_all('#alerts li b','els=>els.map(e=>e.textContent)')
            check(any('not posted' in a for a in alerts) and any('No Final Portfolio score' in a for a in alerts) and not any("don't match" in a for a in alerts), f'alerts: {alerts}')
            # type SLO 9 = 3 for Hale -> met, B, overrides 2
            await pg.select_option('select[data-id="2208"][data-k="8"]', '3'); await pg.wait_for_timeout(200)
            counts = await pg.eval_on_selector_all('.count b','els=>els.map(e=>+e.textContent)')
            check(counts==[14,10,2,2], f'after typing Hale SLO 9 = 3: {counts} == [14,10,2,2]')
            typed = await pg.evaluate("document.querySelector('select[data-id=\"2208\"][data-k=\"8\"]').classList.contains('typed')")
            check(typed, 'typed level is marked')
            # cap D: Fontaine C+ -> D, Delgado A -> D
            await pg.click('details.set summary'); await pg.select_option('#cap','D'); await pg.wait_for_timeout(200)
            ov = await pg.eval_on_selector_all('#ovr li .to','els=>els.map(e=>e.textContent)')
            check(ov==['A → D','C+ → D','D+ → D'], f'cap D overrides (D+ drops to D too) {ov}')
            await pg.select_option('#cap','C-')
            # weights mismatch alert when designed weights changed
            await pg.fill('#weights input[data-g="Practice (WAMAP)"]','0'); await pg.dispatch_event('#weights input[data-g="Practice (WAMAP)"]','change'); await pg.wait_for_timeout(200)
            alerts = await pg.eval_on_selector_all('#alerts li b','els=>els.map(e=>e.textContent)')
            check(any("don't match" in a for a in alerts), 'weights mismatch alert appears when weights differ')
            await pg.click('#resetSet'); await pg.wait_for_timeout(200)
            # filter chips
            await pg.click('.chip[data-f="ovr"]'); vis = await pg.eval_on_selector_all('#tbl tbody tr:not(.hide) td.nm','els=>els.map(e=>e.textContent)')
            check(vis==['Delgado, Marisol','Fontaine, Lucie'], f'override filter rows {vis}')
            await pg.click('.chip[data-f="all"]')
            # download csv
            async with pg.expect_download() as dl: await pg.click('#dl')
            d=await dl.value; path=await d.path(); txt=open(path,encoding='utf-8-sig').read().splitlines()
            check(len(txt)==15 and txt[0].startswith('Student,ID,Final %'), f'download has header + 14 rows ({len(txt)} lines)')
            # load real files through the inputs: gradebook then mastery
            await pg.set_input_files('#fileGb',HERE+'sample-gradebook.csv'); await pg.wait_for_timeout(300)
            counts = await pg.eval_on_selector_all('.count b','els=>els.map(e=>+e.textContent)')
            check(counts[0]==14 and counts[1]==0 and counts[2]==0, f'gradebook alone: nobody meets the gate and nothing changes until levels arrive {counts}')
            await pg.set_input_files('#fileLm',HERE+'sample-mastery.csv'); await pg.wait_for_timeout(300)
            counts = await pg.eval_on_selector_all('.count b','els=>els.map(e=>+e.textContent)')
            check(counts==[14,9,2,3], f'files loaded through the inputs give the same counts {counts}')
            st = await pg.text_content('#stGb'); check('14 students' in st, 'status line: '+st)
            # a wrong file
            open('/tmp/notgrades.csv','w').write('a,b\n1,2\n')
            await pg.set_input_files('#fileGb','/tmp/notgrades.csv'); await pg.wait_for_timeout(300)
            al = await pg.text_content('#alerts'); check("doesn't look like" in al, 'wrong file explained')
            ext=[u for u in reqs if not u.startswith('http://localhost') and 'fonts.g' not in u and not u.startswith('data:') and not u.startswith('blob:')]
            check(not ext, f'no network requests besides fonts: {ext[:3]}')
            check(not errs, f'no page errors {errs[:2]}')
            for w in [760, 390]:
                await pg.set_viewport_size({'width':w,'height':900}); await pg.wait_for_timeout(200)
                sw = await pg.evaluate('document.documentElement.scrollWidth'); check(sw<=w, f'no sideways scroll at {w}: {sw}')
                await pg.screenshot(path=f'{HERE}grades-{w}.png', full_page=False)
            await ctx.close()
        await b.close()
    print('FAILS', len(fails))
asyncio.run(main())
