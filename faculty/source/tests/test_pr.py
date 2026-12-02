import os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'   # faculty/source/
REPO = os.path.dirname(os.path.dirname(HERE.rstrip('/'))) + '/'   # the repo root, served at http://localhost:8765/
import asyncio, json, zipfile, io, math
from playwright.async_api import async_playwright
async def main():
    fails=[]
    def check(c,m):
        print(('PASS ' if c else 'FAIL ')+m)
        if not c: fails.append(m)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        ctx = await b.new_context(viewport={'width':1366,'height':950}, accept_downloads=True)
        pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/faculty/practicals.html'); await pg.wait_for_timeout(800)
        r = await pg.evaluate("(() => { const B = TS82PR.buildP1(); const o = B.blanks.filter(b=>b.open), c = B.blanks.filter(b=>!b.open); return {n:B.blanks.length, sheets:B.sheets.length, per:B.per, open:o.length, d1o:o[0].d1, d1c:c[0].d1, d2o:o[0].d2, hr:o[0].hr, hrc:c[0].hr}; })()")
        print(r)
        check(r['n']==24 and r['sheets']==4 and r['per']==6 and r['open']==12, '24 blanks, 6 a sheet on 4 sheets, half open')
        check(abs(r['d1o']-101.25)<0.01 and abs(r['d1c']-98.73)<0.01, f"diagonals match the Week 3 key (101.2 open, 98.7 closed): {r['d1o']:.2f}, {r['d1c']:.2f}")
        check(abs(r['hr']-(80+120*math.tan(math.radians(1.5))))<1e-6, 'open blanks are higher on the right edge')
        # same code -> same mix; new code -> different
        m1 = await pg.evaluate("TS82PR.buildP1().blanks.map(b=>b.open?1:0).join('')")
        await pg.fill('#p1seed','other'); m2 = await pg.evaluate("TS82PR.buildP1().blanks.map(b=>b.open?1:0).join('')")
        await pg.fill('#p1seed','fall-2026'); m3 = await pg.evaluate("TS82PR.buildP1().blanks.map(b=>b.open?1:0).join('')")
        check(m1==m3 and m1!=m2, 'the mix code reproduces the same blanks')
        # zip download
        async with pg.expect_download() as dl: await pg.click('[data-dl="p1"]')
        d = await dl.value; z = zipfile.ZipFile(await d.path()); names = z.namelist(); print(names)
        check(len(names)==9 and 'practical-1-blanks-key.csv' in names, 'zip has an SVG and a DXF per sheet plus the key')
        import ezdxf, ezdxf.recover
        for n in names:
            if n.endswith('.dxf'):
                open('/tmp/x.dxf','wb').write(z.read(n)); doc, aud = ezdxf.recover.readfile('/tmp/x.dxf')
                from collections import Counter
                cnt = Counter((e.dxftype(), e.dxf.layer) for e in doc.modelspace())
                if n.endswith('sheet-1.dxf'): print(' ', n, dict(cnt), 'errors', len(aud.errors))
                if aud.has_errors: fails.append('dxf '+n)
        svg = z.read('practical-1-blanks-sheet-1.svg').decode(); check('width="304.8mm"' in svg and '#FF0000' in svg and '#0000FF' in svg and 'stroke-width="0.0254"' in svg, 'SVG is 12 x 12 in, red cuts, blue scores, hairlines')
        # P2
        await pg.click('.tab[data-tab="p2"]'); await pg.wait_for_timeout(300)
        r2 = await pg.evaluate("(() => { const B = TS82PR.buildP2(); return {n:B.kits.length, per:B.per, sheets:B.sheets.length, under:B.kits.filter(k=>k.sizes[k.odd]<30).length, over:B.kits.filter(k=>k.sizes[k.odd]>30).length, oddpos:[...new Set(B.kits.map(k=>k.odd))].length, cut:B.sheets[0].filter(s=>s.layer==='CUT').length}; })()")
        print(r2); check(r2['n']==24 and r2['per']==12 and r2['under']==12 and r2['over']==12 and r2['oddpos']>1, '24 kits, 12 a sheet, odd tile too small in half and too big in half, in different spots')
        # tile actually cut at size + kerf/2 each side when compensated
        sz = await pg.evaluate("(() => { const B = TS82PR.buildP2(); const t = B.sheets[0].find(s=>s.layer==='CUT' && s.t==='poly' && s.pts.length===4); return t.pts[1][0]-t.pts[0][0]; })()")
        check(abs(sz-30.2)<1e-6 or abs(sz-29.7)<1e-6 or abs(sz-30.7)<1e-6, f'first tile outline is drawn size plus one kerf: {sz:.3f}')
        async with pg.expect_download() as dl: await pg.click('[data-dl="p2"]')
        d = await dl.value; z = zipfile.ZipFile(await d.path()); check(len(z.namelist())==5, f'P2 zip: {z.namelist()}')
        await pg.screenshot(path=HERE+'pr-p2.png', full_page=False)
        # P3
        await pg.click('.tab[data-tab="p3"]'); await pg.wait_for_timeout(300)
        r3 = await pg.evaluate("(() => { const B = TS82PR.buildP3(); return B.vers.map(v=>[v.label,v.a1,v.a7,Math.abs(v.a1-v.a7)]); })()")
        print(r3); check(len(r3)==4 and all(6<=x[3]<=10 and 55<=x[1]<=75 for x in r3) and len(set((x[1],x[2]) for x in r3))==4, 'four different versions, ∠1 in range, m and n 6 to 10 degrees from parallel')
        # measure the drawn angles from the SVG geometry
        meas = await pg.evaluate("""(() => { const B = TS82PR.buildP3(); const v = B.vers[0]; const div = document.createElement('div'); div.innerHTML = TS82PR.p3Card(v, 'Week 9'); const svg = div.querySelector('svg'); const L = [...svg.querySelectorAll('line')].map(l => ['x1','y1','x2','y2'].map(k => +l.getAttribute(k)));
          const ang = (l) => Math.atan2(-(l[3]-l[1]), l[2]-l[0]) * 180 / Math.PI; const n = ang(L[0]), m = ang(L[1]), t = ang(L[2]); const norm = (a) => ((a % 180) + 180) % 180;
          return {v1: v.a1, v7: v.a7, m1: norm(t - n), m7: norm(t - m), pages: div.querySelectorAll('.pg').length, bar: div.innerHTML.includes('40mm')}; })()""")
        print(meas); check(abs(meas['m1']-meas['v1'])<0.01 and abs(meas['m7']-meas['v7'])<0.01, 'the drawn figure has exactly the key angles')
        check(meas['pages']==2 and meas['bar'], 'each card is two pages with the 40 mm bar')
        await pg.screenshot(path=HERE+'pr-p3.png', full_page=False)
        # print cards: count pages in print area
        await pg.evaluate("window.print = () => {}"); await pg.click('[data-print="p3cards"]'); await pg.wait_for_timeout(200)
        npg = await pg.evaluate("document.querySelectorAll('#printArea .pg').length"); check(npg==48, f'printing 4 versions x 6 copies gives 48 pages: {npg}')
        order = await pg.evaluate("[...document.querySelectorAll('#printArea .k span:first-child')].filter((_,i)=>i%2===0).slice(0,5).map(s=>s.textContent.slice(-1))"); check(order==['A','B','C','D','A'], f'handed out in order: {order}')
        await pg.emulate_media(media='print'); await pg.screenshot(path=HERE+'pr-print.png', full_page=False); await pg.emulate_media(media='screen')
        await pg.click('.tab[data-tab="p1"]'); await pg.wait_for_timeout(200); await pg.screenshot(path=HERE+'pr-p1.png', full_page=True)
        check(not errs, f'no page errors {errs[:2]}')
        for w in [760,390]:
            await pg.set_viewport_size({'width':w,'height':900}); await pg.wait_for_timeout(200)
            check(await pg.evaluate('document.documentElement.scrollWidth')<=w, f'no sideways scroll at {w}')
        await b.close()
    print('FAILS', len(fails))
asyncio.run(main())
