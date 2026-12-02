# Faculty tools: source

The four pages in `faculty/` are built from these templates. Each page is one self-contained file.

- `faculty.css`: the shared look, inlined into every page.
- `*.template.html`: one per page. `{{CSS}}` and the other `{{...}}` slots are filled by `build.py`.
- `make_sample.py`: the made-up class (gradebook CSV and Learning Mastery CSV, with the answers worked out separately) that `grades.html` opens with. Writes `sample.json`.
- `make_cc_sample.py`: the small made-up Canvas export with known problems that `canvas-check.html` opens with. Writes `canvas.template.html.json`.
- `index.template.html.json`: the screenshots on the hub page.
- `tests/`: the headless Chrome checks (they expect the repo served at http://localhost:8765/ and Playwright with Chrome).

Build: `python3 build.py` (writes `../grades.html`, `../canvas-check.html`, `../proof-editor.html`, `../practicals.html`, `../index.html`). Small fixes can also go straight into the built files.
