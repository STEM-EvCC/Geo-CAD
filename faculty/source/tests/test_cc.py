import os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'   # faculty/source/
REPO = os.path.dirname(os.path.dirname(HERE.rstrip('/'))) + '/'   # the repo root, served at http://localhost:8765/
import asyncio, json
from playwright.async_api import async_playwright
FILES=[os.environ.get('TS82_EXPORT', REPO + '../stem-geo/Canvas and WAMAP/TS82-canvas-course.imscc')]   # a real course export to read after the sample
SUMMARY = """() => { const R = TS82CC.analyze(TS82CC.C); const o={}; for (const k of ['bad','warn','mute','ok']) o[k]=R.F[k].map(f=>[f.key, f.items.length, f.items.slice(0,3).map(i=>i.text+' | '+i.sub)]); return {title: TS82CC.C.title, o}; }"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        ctx = await b.new_context(viewport={'width':1366,'height':900})
        pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        reqs=[]; pg.on('request', lambda r: reqs.append(r.url))
        await pg.goto('http://localhost:8765/faculty/canvas-check.html'); await pg.wait_for_function('window.TS82CC && TS82CC.C'); await pg.wait_for_timeout(500)
        s = await pg.evaluate(SUMMARY); print('SAMPLE', s['title']); 
        for k,v in s['o'].items():
            for f in v: print(' ',k,f[0],f[1],f[2][:2])
        counts = await pg.eval_on_selector_all('.count b','els=>els.map(e=>+e.textContent)'); print('  counts', counts)
        await pg.screenshot(path=HERE+'cc-sample.png', full_page=True)
        for f in FILES:
            await pg.set_input_files('#file', f); await pg.wait_for_timeout(2500)
            st = await pg.text_content('#st'); print('\nFILE', f.split('/')[-1], '|', st)
            s = await pg.evaluate(SUMMARY); print(' title', s['title'])
            for k,v in s['o'].items():
                for ff in v: print(' ',k,ff[0],ff[1],ff[2][:2])
        await pg.screenshot(path=HERE+'cc-real.png', full_page=False)
        ext=[u for u in reqs if not u.startswith('http://localhost') and 'fonts.g' not in u and not u.startswith('data:') and not u.startswith('blob:')]
        print('external requests', ext[:3], 'errors', errs[:3])
        for w in [760,390]:
            await pg.set_viewport_size({'width':w,'height':900}); await pg.wait_for_timeout(200)
            print('scrollWidth at', w, await pg.evaluate('document.documentElement.scrollWidth'))
        await b.close()
asyncio.run(main())
