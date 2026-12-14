# Faculty tools: source

The pages in `faculty/` are built from these templates. Each page is one self-contained file.

- `faculty.css`: the shared look, inlined into every page (the same file as STEM 102's faculty pages in the STEM102-tools repo).
- `*.template.html`: one per page. `{{CSS}}` and the other `{{...}}` slots are filled by `build.py`.
- `progress.template.html`: **Class progress** (`progress.html`), the TS 82 version of STEM 102's Class progress page. Three tabs over the same dropped files: Reports, Class messages (`#messages`) and Mastery grid (`#grid`).
- `course-map.json`: what progress.html knows about the course when no course export is dropped: the nine outcomes, the groups and weights, and every assignment's points, group, due day and rubric rows (with the outcome each row is tied to). Made by `make_course_map.py` from the course package, with `--calendar` for the fall 2026 due days (the package has none). No student data.
- `make_progress_sample.py`: the made-up class progress.html opens with (a gradebook export with the live course's quirks, a Learning Mastery export, four rubric downloads), plus the answers worked out separately from the page's code. Writes `progress-sample.json`.
- `make_sample.py`: the made-up class for `grades.html` (the older Final grades page). Writes `sample.json`.
- `make_cc_sample.py`: the small made-up Canvas export with known problems that `canvas-check.html` opens with. Writes `canvas.template.html.json`.
- `index.template.html.json`: the screenshots on the hub page.
- `tests/`: the headless Chrome checks (they expect the repo served at http://localhost:8765/ and Playwright with Chrome).

Build:

```
python3 make_course_map.py path/to/package.imscc course-map.json --calendar   # only when the course changes
python3 make_progress_sample.py                                              # only when the course map changes
python3 build.py                                                             # writes ../*.html
```

Small fixes can also go straight into the built files, but the next build overwrites them.

## Class progress: how it works things out

- **Which column is which assignment:** by name, then by the start of the name (`Week 7 Upload - Checking for parallel` is the map's `Week 7 Upload - First Proofs`). Two columns with the same name (a copy left from an import) count once: the better score, excused only if every copy is. Canvas counts every copy, so the page says when that makes Canvas's total lower. The `Week N Practice` WAMAP sets go in the "not counted" group if the gradebook has one.
- **The grade:** Canvas's arithmetic. Each group's points over points possible, weighted; excused work left out; with nothing else turned in, work with no score counts 0. The weights are read back from Canvas's own totals in the gradebook (a least-squares fit, scaled to the design's total), so the page matches Canvas, and an alert says when they differ from 40 / 50 / 10. Settings can use the design's weights or your own instead.
- **Rubric levels:** a rubric download (Grades, ⋮, Bulk Download Rubrics) gives each row exactly; a row left empty for a student is "not scored". Without one, the gradebook total gives a range for each row.
- **The gate:** the nine outcome rows on the Final Portfolio, each at 3 or better (Settings). A row's level is, in order: a level typed on the student's report, the rubric download, Learning Mastery, the total. Learning Mastery is "latest", which can be Unit 4 or a practical graded after the portfolio, so it only settles a row when no other assignment could have given that level. When the range a row could be in straddles 3, the gate shows "unsure" rather than guessing.
- **The letter to enter:** from the Final Portfolio's due date on. The letter on points, or C- at most (Settings) when the gate isn't met or there's no Final Portfolio. When it differs from Canvas's Final Grade, it goes on the override list. A row not scored or unsure goes under "Check first".
- **The plan for a letter:** the gate's step first when the letter is above C- (the Final Portfolio, or revising its rows below 3), then the fewest other pieces, biggest gain first: missing work still accepted, and uploads below the level revised (Settings can turn revisions off). Each piece is done at Proficient; if Proficient can't get there, the same at Independent. Taking the biggest gains first gives the fewest pieces because each piece adds a fixed amount.
- **Still accepted:** days after the due date by group (Settings; 999 means until the last day), and the last day anything counts (Fri Dec 11, 2026).

## Testing

From the repo root: `python3 -m http.server 8765`, then

```
AXE=path/to/axe.min.js IMSCC=path/to/export.imscc python3 faculty/source/tests/test_progress_page.py
```

Both variables are optional; `BASE=file:///path/to/repo/` works instead of the server. The checks: every made-up student against `make_progress_sample.py`'s answers (grade, letter, gate, letter to enter, work with no score, and the fewest pieces for C, B and A, found there by trying every set); the counts and the override list; a typed level; the Final Portfolio from Learning Mastery and from the totals alone never giving a wrong gate; Canvas weighting Practice at 0% read back from its totals; a dropped course export read the same as `make_course_map.py`; the messages, the mail-merge file and the Canvas link; the grid and its class totals; the tabs by keyboard; printing; nothing sent anywhere but the font server; axe-core (WCAG 2.2 A and AA) on every tab.
