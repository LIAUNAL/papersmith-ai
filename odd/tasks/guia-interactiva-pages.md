# Guía interactiva de Smith en GitHub Pages

Objective: one interactive page (English by default, Spanish on request since S16), modelled on `flujo-aracne.html`, that takes a new user from an empty terminal to a compiled paper. Branch `docs/guia-interactiva`. Delivery: `ask-on-risk`; publishing to GitHub Pages was authorized on 2026-12-30 (L2); merging into main was authorized the same day (L3). Checks: `tests/test_guia_page.py`, `tests/test_language_guard.py`, a Playwright walk of every step.

## Specs

- S1. "revisa drive el archivo que subi hace poco, flujo aracne, quiero un html similar para que quede en el githun pages de este repo smith"
- S2. "la instalacion del setup basico con herdr en la terminal"
- S3. "explicar como instalar papersmitj com pipx como comsndo de terminal"
- S4. "el manejo basico para crear un proyecto en la carpeta documentos (la sugerida) con cd, mkdir, y luego smith init"
- S5. "un ejemplo fe flujo completo, de smith tipo ia aplicada, mostrando cada fase. usa el paper eficienica energetica o qmleeg, la que consideres mejor, mostrando como dewde la terminal de herdr y el smith ui lanzas la idea, plausibilidad, tipo de paper, problema,etc, cada fase y cada panel y gate de smith"
- S6. "si requiees haz una copia del proyecto del paper y recrea o usa los artefactos"
- S7. "mira para crear videos que herramientas necesitas o se uso en el flujo aracne base, o explora, por ej hyperframes"
- S8. "debe ser interactivo y claro para que cualquier usuario pueda trabajar smith desde 0 hasta constuir el paper"
- S9. "pásale la skill de humanización y redundancia y estilo en español a los textos de la html que creaste, pasele playwrigth y revisa calidad y disposcion, ajsuta tambien el responsive para diferentes resoluciones y para movil"
- S10. "asegúrate de incluir el logo de smith, y estilo de paleta de colores del mismo smith ui para la pagina"
- S11. "llevala despues de ajustar a github pages de este repo y pasame el link"
- S12. "los textos captura real y ampliar se traslapab con las capturas, ponlas por fuera. y revisa la velocidsd de la reproducción, es posible incluir contador del tiempo para tener una mejor guia"
- S13. "incluye tambien el panel y explicaciinn de historia IA"
- S14. "alli incluimos panel y explicación para conectar github, usa mismo panel y explicacion y agregalo a la github pages explocativs de smith. verifica wue funcione y actualiza."
- S15. "luego actualiza readme y docuementacion del proyecto y github para incluir el link y relacin con la pagina explicativa de github pages"
- S16. "ahora ajusta la guía interactiva para que se muestre en español en inglés, por defecto pon ingles y el usuario podra pasarla a español como con el selector de idioma del tablero smith ui"

## Tasks

- [x] T1 (S5, S6, S7) Capture the real dashboard from an isolated copy, with element boxes and short clips. Route: inline.
- [x] T2 (S1-S5, S8) Player page `docs/guia/index.html`. Route: inline.
- [x] T3 (S1) Pages workflow, README and docs index links, page test. Route: inline. Risk: item 5 (deploy workflow).
- [x] T4 (S9, S10) Spanish style pass, dashboard palette and logo, responsive layout, enlarged captures. Route: inline.
- [x] T5 (S11) Publish to GitHub Pages and check the live page. Route: inline. Live at https://liaunal.github.io/papersmith-ai/ from `gh-pages` e44381ec.

- [x] T6 (S12, S13) Labels outside the capture, playback clock and speed, chapter on Historia con IA. Route: inline.
- [x] T7 (S14) Chapter "Conectar GitHub" after "Instalar Smith", ported from Morfeo's guide with its screens and tests. Route: inline. Risk: none.
- [x] T8 (S15) Links to the guide from README, docs index, `docs/github-token.md`, package metadata and the repository page. Route: inline. Risk: none.
- [x] T9 (S16) English page with the Spanish catalogue `es.js`, the dashboard's selector, and the board captured in both languages. Route: inline. Risk: none.

## Log

- L1 (2026-12-30), original request, verbatim: "revisa drive el archivo que subi hace poco, flujo aracne, quiero un html similar para que quede en el githun pages de este repo smith, que explique: la instalacion del setup basico con herdr en la terminal. luego, explicar como instalar papersmitj com pipx como comsndo de terminal. luego, el manejo basico para crear un proyecto en la carpeta documentos (la sugerida) con cd, mkdir, y luego smith init. luego, explicar un ejemplo fe flujo completo, de smith tipo ia aplicada, mostrando cada fase. usa el paper eficienica energetica o qmleeg, la que consideres mejor, mostrando como dewde la terminal de herdr y el smith ui lanzas la idea, plausibilidad, tipo de paper, problema,etc, cada fase y cada panel y gate de smith. si requiees haz una copia del proyecto del paper y recrea o usa los artefactos. mira para crear videos que herramientas necesitas o se uso en el flujo aracne base, o explora, por ej hyperframes, debe ser interactivo y claro para que cualquier usuario pueda trabajar smith desde 0 hasta constuir el paper"
- Finding: `flujo-aracne.html` contains no video. It is plain HTML, CSS and JS: scenes with steps, a cursor and typed text.
- Decision: keep that player and show real `smith ui` captures inside it. HyperFrames renders MP4, which is not interactive, so it is not used; short clips are recorded with Playwright.
- Decision: the example is the energy-efficiency workspace (Paper_EEIA). It is the only candidate that holds the idea brief, accepted plausibility, agreed applied-AI type, both gates, three judge rounds and a compiled PDF.
- L2 (2026-12-30), user, verbatim: "pásale la skill de humanización y redundancia y estilo en español a los textos de la html que creaste, pasele playwrigth y revisa calidad y disposcion, ajsuta tambien el responsive para diferentes resoluciones y para movil. luego asegúrate de incluir el logo de smith, y estilo de paleta de colores del mismo smith ui para la pagina, y llevala despues de ajustar a github pages de este repo y pasame el link"
- Style: skills `estilo-natural-es` and `depuracion-redundancias-es`. The repository index (`paper_style_es.py`) of the captions went from 72 to 91; its remaining findings are mostly the second person, kept on purpose in a guide. Numbers, gates and hypotheses were compared step by step with the previous text.
- Design: tokens, radii and system fonts copied from `command_center/static/index.html`; dark by default with a light switch, as the dashboard. No external requests remain.
- Evidence: Playwright walks the 115 steps at 1440x900 and 390x844, and eleven sizes from 320x568 to 2560x1440 show no horizontal overflow, with the screen and buttons inside the window in all of them.
- Evidence: full Python suite, 12868 passed and 30 failed. The failing tests were rerun on the base commit: they fail there too, except `test_command_center_smoke`, which is skipped there and fails here because this worktree has a `.venv` without fastapi. The worktree has no `node_modules` nor `.micromamba`.
- Node and Caztor suites: not run locally; no file of theirs changed.
- Verification: an independent read-only check found no personal data in the captures and no workflow defect. It found four inaccurate statements (G-SOTA, G-SOTA-CITATIONS, G-DECLARATIONS and the phases still open in the example); each was confirmed in `server.py` and corrected.
- Decision: publish from a `gh-pages` branch that holds only `docs/guia`, because the Actions workflow deploys from main and merging was not requested. After a merge, switch the Pages source to "GitHub Actions" and delete that branch.
- L3 (2026-12-30), user, verbatim: "si" (to merging the branch into main), then "revisa los signos de ? por ej: que vas a construir, revisa mismo tipo de error y ajusta".
- Two headings were direct questions without marks and now carry them; two sample notes read as questions and were reworded. Indirect questions keep the accent and take no marks. A test covers it (RED on both headings, then GREEN).
- Evidence: on the merged main checkout, which has the full environment, `npm test` passed 945 of 945 and the Python tests that failed in the worktree passed. The site is now deployed by `pages.yml` from main; `gh-pages` is retired after the first deploy.
- L4 (2026-12-30), user, on the first caption ("Aquí termina el recorrido…"), verbatim: "ewte texto en el resumen es confuso, por que aqui termina?". The caption now introduces the guide and says that the screen shows an advanced board.
- L5 (2026-12-30), user, verbatim: S12 and then S13.
- Playback: a step lasts 4 s plus 55 ms per character (about 180 words a minute), plus what its scene types or moves; it was 3.2 s plus 42 ms. Measured in the browser: 10.8 s for a step planned at 10.6 s, and 4.8 s for one planned at 4.6 s at double speed. Pausing keeps the second; the speed is remembered.
- Historia con IA: chapter 20, ten steps over four captures of the isolated copy. That copy holds decisions and revisions and no conversation, so no private prompt is shown.
- L6 (2026-12-30), user, verbatim: S14 and then S15.
- Port: 17 steps, five real captures with the account covered and three recreated screens, labelled "Recreación". Only the product name, the note of the token and the reasons to connect GitHub changed. No token was created.
- `docs/github-token.md` adds the browser login and fine-grained tokens. Pages and Administration (write) for `--publish-pages` come from GitHub's REST reference for creating a Pages site.
- Evidence: the 141 steps at six sizes from 320x640 to 2560x1300 show no overflow, console error or external request.
- L7 (2026-12-31), user, verbatim: S16.
- Language: `index.html` holds the scenes with their English text and `es.js` replaces words by id. The selector, its options and its storage key (`papersmith-lang`) are the dashboard's. Changing the language keeps the step, the open panel and the playback; the practice starts over, because its folder has another name. Links such as `#github-1` did not change.
- Captures: 56 of the board retaken in English from a fresh copy of the example, plus the three recreated GitHub screens. The two 3D graphs and the five GitHub captures are shared, because their text was already in English.
- Evidence: the 141 steps in both languages at six sizes show no overflow, missing file, console error or external request, and no Spanish text in the English page.
