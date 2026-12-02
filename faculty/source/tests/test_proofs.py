import os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'   # faculty/source/
REPO = os.path.dirname(os.path.dirname(HERE.rstrip('/'))) + '/'   # the repo root, served at http://localhost:8765/
import asyncio, json, os
from playwright.async_api import async_playwright
SOLVE = """() => { const fr = document.getElementById('pv').contentWindow; return fr.eval(`(() => {
  const r = {title: document.getElementById('ptitle').textContent, chip: P.chip, custom: !!P.custom, rows: nRows(), rsub: document.getElementById('rsub').textContent};
  place = {}; const used = new Set();
  for (let i = firstRow(); i <= nRows(); i++) { const st = P.statements[i-1]; place['s'+i] = 'S'+st.id;
    const rc = Object.values(cards).find(c => c.kind==='r' && !used.has(c.id) && st.reasons.includes(c.key)); used.add(rc.id); place['r'+i] = rc.id; }
  r.ok = evaluate().ok;
  // now put a fake in row 2
  const fake = Object.values(cards).find(c => c.kind==='r' && c.fake); const keep = place.r2; place.r2 = fake.id; const e2 = evaluate(); r.fakeCaught = e2.rows[2].kind === 'fake'; place.r2 = keep;
  // swap rows 1 and 2 statements -> order problem
  const a = place.s1, b = place.s2; place.s1 = b; place.s2 = a; const e3 = evaluate(); r.orderCaught = !e3.ok;
  r.figHasSvg = !!document.querySelector('#fig svg');
  return r; })()`); }"""
async def main():
    fails=[]
    def check(c,m):
        print(('PASS ' if c else 'FAIL ')+m)
        if not c: fails.append(m)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        ctx = await b.new_context(viewport={'width':1400,'height':950}, accept_downloads=True)
        pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append('editor: '+str(e)))
        pg.on('frameattached', lambda f: None)
        await pg.goto('http://localhost:8765/faculty/proof-editor.html'); await pg.wait_for_timeout(2500)
        r = await pg.evaluate(SOLVE); print(r)
        check(r['title']=='The other pair of vertical angles' and r['custom'] and r['rows']==6, 'preview shows the example proof from the link')
        check(r['ok'], 'a correct arrangement is marked right'); check(r['fakeCaught'], 'a fake tile is caught'); check(r['orderCaught'], 'rows out of order are caught'); check(r['figHasSvg'], 'figure drawn')
        check(r['rsub'].endswith('Two of these are fakes.'), 'tile note: '+r['rsub'])
        # edit: change title and add a row, preview follows
        await pg.fill('#title','Edited title'); await pg.wait_for_timeout(1200)
        t = await pg.evaluate("document.getElementById('pv').contentDocument.getElementById('ptitle').textContent"); check(t=='Edited title', 'preview follows edits: '+t)
        # rails figure + given first
        await pg.select_option('#fig','rails'); await pg.check('#givenFirst'); await pg.wait_for_timeout(1200)
        r2 = await pg.evaluate("(() => { const d = document.getElementById('pv').contentWindow; return d.eval('({pre: !!P.prefill, first: firstRow(), lab: document.querySelectorAll(\"#fig text\").length})'); })()")
        check(r2['pre'] and r2['first']==2, f'row 1 filled in for students {r2}')
        await pg.uncheck('#givenFirst'); await pg.select_option('#fig','cross')
        # checks list reacts
        await pg.fill('#show','∠9 = ∠9'); await pg.wait_for_timeout(500)
        ch = await pg.text_content('#checks'); check('Show that says' in ch, 'warns when the last row differs from Show that')
        await pg.fill('#show','∠2 = ∠4'); await pg.wait_for_timeout(300)
        link = await pg.input_value('#link'); check(link.startswith('http://localhost:8765/proofs.html#p=z') and len(link) < 2200, f'student link built ({len(link)} chars)')
        # open the link directly in a fresh page
        pg2 = await ctx.new_page(); e2=[]; pg2.on('pageerror', lambda e: e2.append(str(e)))
        await pg2.goto(link); await pg2.wait_for_timeout(1200)
        check(await pg2.text_content('#ptitle')=='Edited title', 'the link opens the proof on its own')
        chips = await pg2.eval_on_selector_all('#pick-more .chip','els=>els.map(e=>e.textContent)'); check(chips==['Practice A'], f'More proofs row shows it {chips}')
        # built-in proofs still work
        await pg2.close(); pg2 = await ctx.new_page(); pg2.on('pageerror', lambda e: e2.append(str(e)))
        await pg2.goto('http://localhost:8765/proofs.html#proof-2'); await pg2.wait_for_timeout(800)
        check(await pg2.text_content('#ptitle')=='Alternate interior angles', 'built-in #proof-2 still opens')
        check(await pg2.is_hidden('#more-row'), 'More proofs row hidden when there are none')
        # hostile link: script in text, svg figure
        spec={'chip':'<b>x</b>','title':'<img src=x onerror="window.pwned=1">','given':'<script>window.pwned=2</script>','show':'a','rows':[{'statement':'<img src=x onerror="window.pwned=3">','reason':'<svg onload="window.pwned=4">','needs':[],'hint':'<img src=x onerror="window.pwned=5">'}],'fig':{'type':'image','src':'javascript:alert(1)'},'fakes':[{'text':'<i>f</i>','why':'<img src=x onerror="window.pwned=6">'}]}
        code = await pg.evaluate("s => TS82PE.encode(s)", spec)
        await pg2.goto('http://localhost:8765/proofs.html#p='+code); await pg2.wait_for_timeout(1000)
        pw = await pg2.evaluate("window.pwned||0"); imgs = await pg2.evaluate("document.querySelectorAll('#ptitle img, #pgiven img, #pgiven script, #fig img, .tile img').length")
        check(pw==0 and imgs==0, f'hostile link runs nothing (pwned={pw}, injected elements={imgs})')
        # a cut-off link
        await pg2.goto('http://localhost:8765/proofs.html#p=zAAAA'); await pg2.wait_for_timeout(800)
        check('didn' in (await pg2.text_content('#bubble')), 'a broken link explains itself')
        # proofs-extra.json adds a row for everyone
        await pg.click('#newP'); await pg.wait_for_timeout(300)
        async with pg.expect_download() as dl: await pg.click('#dlAll')
        d = await dl.value; data = json.load(open(await d.path())); check(len(data)==2, f'download has my {len(data)} proofs')
        json.dump(data, open(REPO+'proofs-extra.json','w'))
        await pg2.goto('http://localhost:8765/proofs.html'); await pg2.wait_for_timeout(1200)
        chips = await pg2.eval_on_selector_all('#pick-more .chip','els=>els.map(e=>e.textContent)'); check(chips==['Practice A','New proof'], f'proofs-extra.json adds More proofs: {chips}')
        os.remove(REPO+'proofs-extra.json')
        check(not errs and not e2, f'no page errors {errs[:2]} {e2[:2]}')
        await pg.screenshot(path=HERE+'pe.png')
        await pg.set_viewport_size({'width':390,'height':900}); await pg.wait_for_timeout(300)
        check(await pg.evaluate('document.documentElement.scrollWidth')<=390, 'no sideways scroll at 390')
        await b.close()
    print('FAILS', len(fails))
asyncio.run(main())
