import os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'   # faculty/source/
REPO = os.path.dirname(os.path.dirname(HERE.rstrip('/'))) + '/'   # the repo root, served at http://localhost:8765/
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for w,sch in [(1366,'light'),(760,'light'),(390,'light'),(1366,'dark')]:
            ctx = await b.new_context(viewport={'width':w,'height':900}, color_scheme=sch); pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8765/faculty/'); await pg.wait_for_timeout(500)
            print(w, sch, 'scrollWidth', await pg.evaluate('document.documentElement.scrollWidth'), errs)
            await pg.screenshot(path=f'{HERE}hub-{w}-{sch}.png', full_page=True)
            if w==1366 and sch=='light':
                hrefs = await pg.eval_on_selector_all('a[href]','els=>[...new Set(els.map(e=>e.href))]')
                for h in hrefs:
                    if 'localhost' in h:
                        r = await pg.request.get(h); print('  ', r.status, h)
            await ctx.close()
        await b.close()
asyncio.run(main())
