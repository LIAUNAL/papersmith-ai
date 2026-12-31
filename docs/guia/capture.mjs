// Captures the dashboard screens shown by docs/guia/index.html.
//
//   PLAYWRIGHT=<dir with node_modules/playwright> \
//   FULL=<login URL of a finished workspace> EMPTY=<login URL of a fresh one> \
//   [GUIDE_LANG=es] node docs/guia/capture.mjs [shot-id ...]
//
// The guide shows the dashboard in the language of its text. English, the
// default, is saved in shots/en/ and SHOTS_EN; Spanish in shots/ and SHOTS.
// shots.spec.json names what each shot looks for with the Spanish labels, and
// shots.en.json holds the English label of each one.
//
// Serve COPIES of the workspaces: the dashboard writes derived files when it
// starts. Each shot is saved as shots/<id>.webp, and shots.js records the box
// of every marked element, so the page can point at it. Home paths, workspace
// paths and e-mail addresses are rewritten in the page before the capture.
import { createRequire } from 'node:module';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { readBoxes, writeBoxes } from './boxes.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const { chromium } = createRequire(join(process.env.PLAYWRIGHT, 'x.js'))('playwright');
const LANG = process.env.GUIDE_LANG === 'es' ? 'es' : 'en';
const OUT = LANG === 'es' ? join(HERE, 'shots') : join(HERE, 'shots', 'en');
const W = 1200, H = 720, SCALE = 1.6, LANES = 5;

const tab = (id) => `navigateTab('${id}')`;
const drawer = (i) => `navigateTab('pipeline'); openDrawer(${i})`;

// ws: which workspace; go: script that reaches the screen; at: element scrolled
// under the top bar (into: scrolled to the centre of its drawer); expand: text of
// the folds to open; marks: name -> selector, or [selector, enclosing selector].
const labels = LANG === 'es' ? [] : Object.entries(JSON.parse(readFileSync(join(HERE, 'shots.en.json'), 'utf8'))).sort(([a], [b]) => b.length - a.length);
const spec = labels.reduce((text, [es, en]) => text.replaceAll(es, en), readFileSync(join(HERE, 'shots.spec.json'), 'utf8'));
const SHOTS = JSON.parse(spec)
  .map((s) => ({ ...s, go: s.drawer !== undefined ? drawer(s.drawer) : tab(s.tab) }));

const wanted = process.argv.slice(2);
// The GitHub screens and their boxes belong to github-screens.mjs.
const todo = SHOTS.filter((s) => s.ws !== 'github' && (!wanted.length || wanted.includes(s.id)));
mkdirSync(OUT, { recursive: true });
const boxesFile = join(HERE, 'shots.js');
const all = readBoxes(boxesFile), boxes = LANG === 'es' ? all.SHOTS : all.SHOTS_EN;

const browser = await chromium.launch({ channel: 'chrome', args: ['--use-gl=angle', '--use-angle=gl-egl', '--ignore-gpu-blocklist', '--enable-gpu'] });
const encoder = await (await browser.newContext()).newPage();

function scrub([user, lang]) {
  const rules = [[new RegExp(`\\b${user}\\b`, 'g'), lang === 'es' ? 'usuario' : 'user'], [/\/(?:tmp|home|Users)\/[^\s"'<>)]*?\/(?=eficiencia-energetica)/g, '~/Documents/'],
    [/\/(?:home|Users)\/[^/\s"'<>)]+/g, '~'], [/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, lang === 'es' ? 'autor@universidad.edu' : 'author@university.edu']];
  if (lang === 'en') rules.push([/eficiencia-energetica/g, 'energy-efficiency'], [/Eficiencia energetica/g, 'Energy efficiency']);
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const v = rules.reduce((t, [a, b]) => t.replace(a, b), n.nodeValue);
    if (v !== n.nodeValue) n.nodeValue = v;
  }
}

async function webp(png, blur, scale) {
  const data = await encoder.evaluate(async ([data, blur, k]) => {
  const img = new Image(); img.src = `data:image/png;base64,${data}`; await img.decode();
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  c.getContext('2d').drawImage(img, 0, 0);
  if (blur) {
  const [x, y, w, h] = blur.map((v) => v * k), g = c.getContext('2d');
  g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.filter = `blur(${7 * k}px)`; g.drawImage(img, 0, 0); g.restore();
  }
  return c.toDataURL('image/webp', 0.82).split(',')[1];
}, [png.toString('base64'), blur, scale]);
  return Buffer.from(data, 'base64');
}

async function frameOf(page, s) {
  await page.evaluate(s.go);
  if (s.run) await page.evaluate(s.run);
  const src = () => page.locator(s.frame).first().getAttribute('src', { timeout: 8000 });
  await page.waitForTimeout(1500);
  return src();
}

// The 3D graphs move: record a short WebM beside a still that serves as poster.
// The recording starts before the graph loads. Cut that part and make it loop with
//   ffmpeg -ss <seconds> -i <id>.webm -filter_complex \
//     "[0:v]setpts=PTS/2,fps=25,split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1" \
//     -an -c:v libvpx-vp9 -crf 36 -b:v 0 out.webm
async function clip(s, url) {
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: OUT, size: { width: W, height: H } } });
  const page = await ctx.newPage();
  await page.context().addCookies(await cookies());
  await page.goto(url);
  await page.waitForTimeout(6000);
  writeFileSync(join(OUT, `${s.id}.webp`), await webp(await page.screenshot(), null, 1));
  await page.waitForTimeout(5000);
  await page.close();
  await page.video().saveAs(join(OUT, `${s.id}.webm`));
  await page.video().delete();
  await ctx.close();
  boxes[s.id] = {};
}

let login;
const cookies = () => (login ??= (async () => {
  const ctx = await browser.newContext();
  await (await ctx.newPage()).goto(process.env.FULL);
  return ctx.cookies();
})());

async function lane(items) {
  const pages = {};
  for (const s of items) {
    let page = pages[s.ws];
    if (!page) {
      const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: SCALE });
      await ctx.addInitScript((lang) => { try { localStorage.setItem('papersmith-lang', lang); } catch { /* sandboxed frame */ } }, LANG);
      page = pages[s.ws] = await ctx.newPage();
      await page.goto(process.env[s.ws === 'empty' ? 'EMPTY' : 'FULL']);
      await page.waitForTimeout(3500);
    }
    if (s.frame) { // a graph in a tab of its own, as the dashboard's button opens it
      await clip(s, new URL(await frameOf(page, s), page.url()).href);
      continue;
    }
    await page.evaluate(() => { document.querySelector('.drawer.open .drawer__close, .drawer__close')?.click(); window.scrollTo(0, 0); });
    await page.evaluate(s.go);
    // The panels fill from the API: wait for what the shot shows, then settle.
    const first = [Object.values(s.marks ?? {})[0] ?? s.at ?? 'body'].flat()[0];
    for (const sel of [s.at, s.expand || s.run ? null : first]) {
      if (sel) await page.locator(sel).first().waitFor({ state: 'visible', timeout: 12000 }).catch(() => {});
    }
    await page.waitForTimeout(s.wait ?? 700);
    await page.evaluate((texts) => {
      for (const sum of document.querySelectorAll('.tab-pane.active summary')) {
        if (texts.some((t) => sum.textContent.includes(t))) sum.parentElement.open = true;
      }
    }, s.expand ?? []);
    if (s.expand) await page.waitForTimeout(900);
    if (s.run) { await page.evaluate(s.run); await page.waitForTimeout(s.after ?? 700); }
    for (const [sel, text] of Object.entries(s.fill ?? {})) await page.locator(sel).first().fill(text, { timeout: 2500 }).catch(() => console.log(`MISSING ${s.id} fill`));
    await page.addStyleTag({ content: `${(s.hide ?? []).concat('#boardRefreshBanner, .board-refresh-banner').join(',')} { display: none !important; }` });
    if (s.at) {
      await page.locator(s.at).first().evaluate((el) => {
        const bar = document.querySelector('.topbar')?.getBoundingClientRect().height ?? 0;
        window.scrollBy(0, el.getBoundingClientRect().top - bar - 14);
      }, null, { timeout: 2500 }).catch(() => console.log(`MISSING ${s.id} at`));
      await page.waitForTimeout(400);
    }
    if (s.into) {
      await page.locator(s.into).first().evaluate((el) => el.scrollIntoView({ block: 'center' }), null, { timeout: 2500 }).catch(() => console.log(`MISSING ${s.id} into`));
      await page.waitForTimeout(300);
    }
    await page.evaluate(scrub, [process.env.USER || 'user', LANG]);
    writeFileSync(join(OUT, `${s.id}.webp`), await webp(await page.screenshot(), s.blur, SCALE));
    const found = {};
    for (const [name, sel] of Object.entries(s.marks ?? {})) {
      const [css, outer] = [sel].flat();
      const b = await page.locator(css).first().evaluate((el, o) => {
        const r = (o ? el.closest(o) : el).getBoundingClientRect();
        return { x: r.x, y: r.y, width: r.width, height: r.height };
      }, outer, { timeout: 1500 }).catch(() => null);
      const box = b && [Math.max(0, b.x), Math.max(0, b.y), Math.min(W, b.x + b.width), Math.min(H, b.y + b.height)].map(Math.round);
      if (!box || box[2] <= box[0] || box[3] <= box[1]) console.log(`MISSING ${s.id}.${name}`);
      else found[name] = [box[0], box[1], box[2] - box[0], box[3] - box[1]];
    }
    boxes[s.id] = found;
  }
}

await Promise.all(Array.from({ length: LANES }, (_, k) => lane(todo.filter((_, i) => i % LANES === k))));
await browser.close();
writeBoxes(boxesFile, all);
console.log(`${todo.length} shots (${LANG})`);
