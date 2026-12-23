# Anti-AI-Slop Plan: LogLens
> Audit Date: 2026-12-23 | Status: Completed (117/117 Playwright tests passing) | Viewports: 1440×900 (Dark/Light), 375×812, 320×700
> Scores: 16/42 Slop & Swarm Triggers Present/Partial (26 Clean/N/A) | 4/10 Vital States Strong (6 Partial/Missing) | 12/20 Vibe Security Hardened (4 Vulnerable/Partial, 4 N/A) | Browser Console Errors: 0
> Design Philosophy: An offline-first, single-file macOS developer forensics console where monochrome chrome stays quiet so high-density timelines, call trees, and real latency telemetry carry all visual weight.

---

## 1. Design Direction & Tokens
- **Voice & Palette (60:30:10):** 60% calibrated slate/cream canvas (`--bg-0` / `--bg-1`), 30% structural hairline surfaces (`--bg-2` / `--bdr`), 10% Console Amber (`--amber`) strictly for primary action and active selection. Fix missing `--t0` (60 refs) and bootstrap theme synchronously in `<head>` with CSS `color-scheme: light dark` before first paint (zero dark/light flash). Remove dead selectors for retired themes (`aurora`, `forest`, `crimson`, `nordic`, `solarized`).
- **Type Scale:** Preserve native SF Pro / SF Mono zero-download stack (`--ui`, `--display`, `--mono`) with `tabular-nums` globally on telemetry, `text-wrap: balance` on headings/modal titles, `text-wrap: pretty` on prose, and `>=11px` floor (promote 10 rules currently at `9–10px`).
- **Surfaces, Radii & Restraint:** Concentric radii (`inner = max(0, outer - padding)`). Keep resting summary/stats/settings cards flat via tonal steps + `6–8%` hairlines (`--bdr-d`); reserve `--shd`/`--shd-lg` + `backdrop-filter` strictly for elevated floating sheets, modals, and menus. Keep `<input>`/`<select>`/`<textarea>` borders `>=3:1` contrast and never suppress `:focus-visible` outlines.

---

## 2. Verified Evidence Summary

### A. Security Findings (`20 Vibe` + `76 Code` — Client-Only Single-File Stack)
> Server-side checks (`01–06`, `08–12`, `14–15`, `19`, DB/RLS, OAuth/JWT, Payments, Webhooks) are **N/A** for the core static `loglens.html` artifact (no backend, DB, auth server, or payment layer). Never claim "100% secure".

| ID | Status | Severity | Evidence (`file:line`) | Concrete Finding |
|---|---|---|---|---|
| **Vibe-17 / Sec-5.2** | **Vulnerable** | **Critical** | `loglens.html:11764` | `UTILS.renderMarkdown()` turns `[x](javascript:alert(1))` into live XSS (no protocol allowlist after `esc()`) and omits `rel="noopener noreferrer"` on `target="_blank"`. |
| **Vibe-17 / P34** | **Vulnerable** | **Critical** | `loglens.html:26957, 27037, 27040` | `AI Insights` injects unescaped `slow.thr` into `aria-label` and `<strong>` (while `errHot.rule` and `sla.worst.elementName` right below are escaped) — stored DOM XSS via crafted log thread name. |
| **Sec-5.2 / Eval** | **Vulnerable** | **Critical** | `loglens.html:30585` | `loadPlugin(code)` runs `new Function(code)` directly on the **main window thread**, bypassing the Web Worker sandbox (`L22759`). |
| **P34 / Inline JS** | **Vulnerable** | **High** | `loglens.html:17032, 17240, 17244, 19087` | `89` inline `on*` attributes in source (`21` in loaded DOM). `PIN._render` (`L17032`) serializes entire log node JSON into `onclick="PIN.toggle(...)"` (XSS + circular-ref crash + DOM bloat). `VER.show` (`L17240, L17244`) interpolates imported `e.v` and `_meta.version` unescaped into `onclick` and HTML. |
| **Sec-2.6 / LocalStorage** | **Partial** | **High** | `loglens.html:24201-24220` | Stores `ll-ds-auth`, `ll-ds-aws-key`, `ll-ds-aws-secret`, `ll-git-token`, and `ll-jira-webhook` in plaintext `localStorage` with no `sessionStorage`/ephemeral option, no clear-credentials button, and no `BroadcastChannel` wipe. `exportAll()` (`L25376`) uses an inverted native `confirm()` where OK exports secrets. |
| **Vibe-18** | **Vulnerable** | **High** | `loglens.html:12019` | `LJP.parse(xml)` passes raw XML to `DOMParser().parseFromString(..., 'application/xml')` with no size cap or `<!DOCTYPE`/`<!ENTITY` rejection. |
| **Sec-9.5** | **Partial** | **Medium** | `loglens.html:19604, 20155, 20977, 23125` | Dynamic remote script/ESM imports (`three.min.js` r125 on `ajax.googleapis.com` and `d3@7` on `cdn.jsdelivr.net`) lack SRI `integrity="sha384-..."` and contradict strict zero-network expectations unless opt-in. |
| **Vibe-13** | **Partial** | **Low** | `loglens.html:11723, 22901` | Uses `Math.random()` for rule/plugin IDs (`gid()`, plugin ID) instead of `crypto.randomUUID()` with fallback. |

### B. Slop Patterns, Wondel.ai Lenses & Swarm-Caught Regressions
| ID | Status | Severity | Evidence | Concrete Finding |
|---|---|---|---|---|
| **P32 (Dead Control)** | **Present** | **Critical** | `loglens.html:9297, 25603` + live Desktop | Header **`Export ▾` (`#btn-exp-menu`) starts `disabled` and is never enabled anywhere in JS**, even with `demo-springboot.log` loaded (`SYS_STATUS // LOG_LOADED`). |
| **P40 (Mobile Clip / 320px)** | **Present** | **Critical** | Live `375×812` & `320×700` + `loglens.html:928, 3318` | `28/53` controls overflow past `375px` (`30/53` at `320px`, up to `x=1083px`). Header clips `Traces`/`Tree` and hides `Analysis`/`Export`/`Obsidian`/`Settings`/`Help`. Split view stays side-by-side (Waterfall bars `0–15px`). Footer collides `LOG_LOADEDFS API ✓`. `48/53` (`90.6%`) controls `<44×44px`. |
| **P31 (Fake Telemetry / Race)** | **Present** | **High** | `loglens.html:23278-23294, 23474-23486, 32956, 33868` + `final_step_41.png` | (1) 3D View renders fake `Math.random()` towers and `Op-0..Op-23` graph links when `flat.length === 0`. (2) Stats `countUp()` stops/renders `15` for `ACTIVE THREADS` while top bar says `16 THREADS`, and `31%` for `3 of 9 rules matched` (`33.3%`). |
| **P39 / P37 / Copy Bugs** | **Present** | **High** | `loglens.html:23268, 24317, 27009, 19060+` | Startup toast mentions non-existent `"New"` button (`L24317`). `3D` shows `node(s)` (`L23268`). AI Insights prints `"Average 1 events/thread"` (`L27009`). Unparsed Analyzer says `"No analysis run yet. Parse a log first."` after a log is already loaded. |
| **Design Token Drift** | **Present** | **High** | `loglens.html:1-95` (60 refs) | **`var(--t0)` is used 60 times but never defined** anywhere in `loglens.html`. No zero-flash `<head>` theme init script (`L11820` runs after `9,179`-line `<head>`). `color-scheme` missing. `UTILS.ibg` (`L11750`) hardcodes `dataset.theme==='ivory'`, missing `paper`/`blueprint`/`light`. Dead selectors for 5 removed themes (`L175, L222, L433-440, L6313-6316`). |
| **P41 (A11y / Labels)** | **Present** | **High** | Live DOM + `loglens.html:17245, 9212` | `91/93` form controls lack `<label for>`/`aria-label` (`3` visible in Split, `46` in Settings, `#compare-session` in Stats). `125` hidden buttons lack `aria-label`. Version History close button (`L17245`) has wrong `aria-label="Close schema validation result"`. Traces KPI cards, filter chips, sort headers, and LQL `History:` pill are `<div>` instead of `<button>`. |
| **P06 (Tooltip Bug)** | **Present** | **High** | `loglens.html:32929-32952` + live Desktop | Clicking `Obsidian ▾` or `Analysis ▾` strands `#ll-tip` at `(0, 0)` directly over the `LogLens` logo (`show()` sets `.vis` without positioning/clamping or hiding on zero-coord events). Also `tooltip.js`/`tooltip.css` (`data-tooltip`) are sitting unused in root (`0` refs in `loglens.html`). |
| **Contrast (Light / Dark)** | **Present** | **High** | Live `Ivory` & `Obsidian` | Ivory Waterfall bar labels render dark text on saturated red/purple/green (`⚠ 312.0ms` barely legible). Obsidian native `✦ Critical` checkbox renders stark `#fff`. Desktop `1440px` Split right pane clips `Collapse All` (`Collap`), `Map`, `⑂ Filter`, and Tree `✦ Critical`. |
| **P15 / P27 (Emoji Icons)** | **Present** | **Medium** | `loglens.html:9827-9927, 10361, 10457, 17514, 20092, 27031, 27840` | `14+` emoji icons (`🚀⚡💡🔥🎯`, plus `🚨⚠️🧵⏱️🔍🔗📋` in LQL & Help tabs) clash with monochrome SVG console language. |
| **P35 (CTA Inflation & Pill Soup)** | **Present** | **Medium** | Live `Traces` & `final_step_41.png` | Traces renders `16` simultaneous filled amber `Filter` buttons (`1` per row). Stats `SCOPE:` wraps `18` worker pills across 2 rows instead of a compact `<select>`/`overflow` rail. |
| **P42 / VS #10 (Native Dialogs)** | **Present** | **Medium** | `loglens.html:13044, 21545, 21550, 21745, 25376, 31838` | `6` blocking native `confirm()`/`prompt()` calls (delete rule, new config, reset defaults, delta parse, export credentials, new pin group). |
| **VS #4 / #2 / Motion** | **Partial** | **Medium** | `loglens.html` static scan | `navigator.onLine`: `0`, `overscroll-behavior`: `0`, `scrollbar-gutter`: `0`, `100dvh`: `0` (`5` uses of `100vh`), `text-wrap: balance/pretty`: `0`, `safe-area-inset`: `0`. `21` `outline: none` rules (verify `:focus-visible` fallback). |
| **Operational (`H1–H18`)** | **Review** | **Info** | Repo / Deployment | `H3` Clean repo (8 pre-existing uncommitted files present; audit `git log` for accidental logs/keys). `H6` Data minimization (clear `localStorage` tokens on disconnect). `H13` Error boundary/alerting (optional client telemetry remains off by design). `H1, H2, H4, H5, H7–H12, H14–H18`: **N/A** (offline local-first HTML app with no backend, accounts, email, or billing). |

---

## 3. Sequenced Execution Batches

### Batch 1 — Tokens, Zero-Flash Theme & Typography
- [x] **Task 1.1: Add zero-flash `<head>` theme bootstrap & `color-scheme`** (`Global Invariant`, `Craft #2`) — `loglens.html:2-8, 11820-11854`
  - **Issue / Fix:** Add a tiny synchronous inline `<script>` in `<head>` reading `localStorage.getItem('ll-t')` (with alias map + `data-theme-type`) before `<style>`, and declare `color-scheme: dark` / `color-scheme: light` per `[data-theme-type]`.
  - **Verify:** Reload in `ivory`, `paper`, and `blueprint` — zero dark flash before first paint.
- [x] **Task 1.2: Define `--t0` (or replace 60 refs with `--t1`) and prune dead theme CSS** (`Token Integrity`) — `loglens.html:25, 175-267, 433-440, 6313-6316, 11750`
  - **Issue / Fix:** Define `--t0: oklch(98% 0.004 55)` in dark / `--t0: oklch(18% 0.015 55)` in light, update `UTILS.ibg()` to check `dataset.themeType === 'light'`, and remove unused `aurora`/`forest`/`crimson`/`nordic`/`solarized` selectors.
  - **Verify:** `grep -c 'data-theme=aurora\|data-theme=forest\|data-theme=crimson' loglens.html` returns `0`; active modal/help/stats headings read crisp in all 5 themes.
- [x] **Task 1.3: Enforce `>=11px` type floor, `text-wrap`, `tabular-nums`, and `100dvh`** (`Web-Typography`, `Craft #5`) — `loglens.html:417, 479, 590, 606, 3794, 3965-3968, 4627, 5702, 5742, 5905, 5975`
  - **Issue / Fix:** Bump `9–10px` rules to `11px` (`10.5px` micro badges only where space-locked), add `text-wrap: balance` on `h1–h4`/`.m-title`/`.emp-guide-title`, `text-wrap: pretty` on prose, and swap `100vh` → `100dvh` with `env(safe-area-inset-bottom)` on shell/footer.
  - **Verify:** `0` sub-`10.5px` rules in CSS; `200%` browser zoom keeps layouts readable.

### Batch 2 — Honest Copy, Grammar & Emoji Cleanup
- [x] **Task 2.1: Fix broken toast, pluralization, and fake/confusing labels** (`Pattern 1, 15, 27, 37, 39`) — `loglens.html:23268, 24317, 27009, 27031, 30039`
  - **Issue / Fix:** Change startup toast (`L24317`) to reference real actions (`Open Log File` / `Try Demo`). Fix `node(s)` (`L23268`) with a `plural(n, 'node')` helper. Fix `"Average 1 events/thread"` (`L27009`) to `event`/`events`. Rename `AI Insights · ⚡ Heuristic` (`L27030-27031`) to `Heuristic Insights` (remove `⚡` and `"AI"` hype since it is deterministic math). Fix `Unparsed Analyzer` empty state when a log is already loaded.
  - **Verify:** Load `demo-springboot.log`; inspect toast, Stats, 3D footer, and Settings Unparsed panel.
- [x] **Task 2.2: Replace emoji UI chrome with monochrome inline SVGs** (`Pattern 15`) — `loglens.html:9827-9927, 10361, 10457, 17514, 20092, 27840`
  - **Issue / Fix:** Replace `🚀⚡💡🔥🎯🚨⚠️🧵⏱️🔍🔗📋` in Help tabs, LQL presets, Stats filter chips, and Graph HUD chips with crisp 13–14px monochrome SVGs (matching `.ico svg` stroke weight `1.75`).
  - **Verify:** Visual scan of Help, Stats, LQL, and Graph shows unified monochrome iconography.

### Batch 3 — Layout, Desktop Split Overflow & Mobile Reflow (`375px` / `320px`)
- [x] **Task 3.1: Fix Desktop `1440px` Split pane toolbar clipping & Waterfall bar clipping** (`P40`, `Visual Hierarchy`) — `loglens.html:928-1050, 3318`
  - **Issue / Fix:** Make `.res-split .tree-toolbar` wrap cleanly or move secondary buttons into compact icon+tooltip pills / overflow menu so `Collapse All`, `Map`, `Filter`, and `Critical` are 100% visible at `1440px` (50/50 split). Auto-fit Waterfall track zoom on initial demo load so bars are legible inside the pane.
  - **Verify:** At `1440×900`, `0` Split toolbar buttons extend past `1440px`.
- [x] **Task 3.2: Stack Split view vertically on mobile (`<=768px`), fix header/footer overflow & `>=44px` touch targets** (`P40`, `ios-hig-design`, `M12`) — `loglens.html:658, 928, 3318` + `@media (max-width: 768px)`
  - **Issue / Fix:** Switch `.res-split` to `flex-direction: column` (or tab switcher) below `768px`; make header nav horizontally scrollable with mask + hide secondary labels; fix sub-header `/` badge overlap on `All Traces`; wrap/hide redundant footer items so `SYS_STATUS` and `FS API ✓` never collide; enforce `min-height: 44px; min-width: 44px` hit areas on mobile interactive controls (or clean touch padding).
  - **Verify:** At `375×812` and `320×700`, `0` text collisions, `0` hidden primary tabs, readable Waterfall & Tree rows.
- [x] **Task 3.3: Collapse Stats `SCOPE:` pill soup into compact selector / scrollable rail** (`P14`, `P35`, `U12`) — `final_step_41.png` + Stats renderer
  - **Issue / Fix:** Replace 18 wrapped `worker-1..16` pills with `Active` / `All Threads (16)` toggle + a searchable `<select>` (or single-line horizontal rail with peek) for individual threads. In Traces, downgrade the 16 repeated solid amber `Filter` buttons to subtle ghost/outline buttons (`btn-g`).
  - **Verify:** Stats `SCOPE:` occupies 1 row; Traces has `<=1` primary filled CTA.

### Batch 4 — Surfaces, Contrast & Control Styling
- [x] **Task 4.1: Fix Ivory/Light Waterfall bar label contrast & native checkbox** (`Contrast Floor`, `P11`) — CSS `.g-bar` + `#gantt-crit-chk` / `#tree-crit-chk`
  - **Issue / Fix:** Force crisp `#fff` (or theme-aware luminance calculation) on saturated red/purple/green/blue Waterfall bars in light themes; add `accent-color: var(--amber)` (or custom styled checkbox) on `#gantt-crit-chk` and `#tree-crit-chk` so they stop rendering bright `#fff` squares in Obsidian dark mode.
  - **Verify:** All Waterfall bar labels achieve `>=4.5:1` contrast in both `obsidian` and `ivory`.
- [x] **Task 4.2: Remove `outline: none` traps & standardize flat resting cards** (`Border Restraint #7`, `Visual Geometry`) — `loglens.html:672, 1184, 1491, 2535, 2554, 7522, 8128, 8424, 8898`
  - **Issue / Fix:** Replace bare `outline: none` with `:focus:not(:focus-visible) { outline: none }` while keeping high-contrast `2px solid var(--amber)` `:focus-visible` rings. Ensure `<input>`/`<select>`/`<textarea>` borders meet `>=3:1` contrast.
  - **Verify:** Keyboard Tab walk across Header, Split, Stats, Traces, Settings shows clear focus ring on every interactive control.

### Batch 5 — 10 Vital States & Dead Control Fixes
- [x] **Task 5.1: Enable `#btn-exp-menu` ("Export ▾") when log data loads** (`P32`, `VS #1/#10`) — `loglens.html:9297, 25603` + `UI.render()`
  - **Issue / Fix:** Enable `$('btn-exp-menu').disabled = !(trees && Object.keys(trees).length)` inside `UI.render()` (and re-disable on clear/reset).
  - **Verify:** After clicking `Try Demo`, `Export ▾` is enabled and opens CSV/JSON/SVG/PNG/HTML export menu.
- [x] **Task 5.2: Fix Stats `countUp()` accuracy & remove fake 3D `Math.random()` data** (`P31`, `VS #1`) — `loglens.html:23278-23294, 23474-23486, 32956-32978, 33863-33870`
  - **Issue / Fix:** Use exact final values immediately under `prefers-reduced-motion` and snap `countUp()` reliably (cancel prior rAF on same element via `WeakMap` so rapid re-renders never stop at `15`/`31%`; fix rule-coverage rounding to `Math.round(matched/total*100)` = `33%`). In 3D View (`L23278`, `L23474`), replace random demo towers/graph with an honest empty state CTA (`Load Demo Log` / `Open Log File`).
  - **Verify:** Top bar `16 THREADS` === `ACTIVE THREADS: 16`; `3 of 9 rules matched` === `33%`; 3D view with no log shows empty state, not fake bars.
- [x] **Task 5.3: Fix `#ll-tip` `(0, 0)` positioning bug & replace blocking `confirm()`/`prompt()`** (`P06`, `P42`, `VS #10`) — `loglens.html:32915-32952, 13044, 21545, 21550, 21745, 25376, 31838`
  - **Issue / Fix:** Hide `#ll-tip` on pointerdown/click/focus-out AND guard `position(x, y)` to anchor to `target.getBoundingClientRect()` when `x === 0 && y === 0` and clamp `left >= 8, top >= 8`. Replace `exportAll()` inverted `confirm()` (`L25376`) with an explicit in-app modal (`Export without credentials (Safe)` vs `Include credentials`); swap rule delete / reset `confirm()` for undoable toast or in-app dialog.
  - **Verify:** Clicking `Obsidian ▾` or `Analysis ▾` never pins a tooltip over the logo; `Export All` shows explicit labeled choice.
- [x] **Task 5.4: Add `navigator.onLine` status indicator & semantic `<button>` / `<label>` a11y fixes** (`VS #4`, `VS #9`, `P41`) — `loglens.html:17245, 24200-24220`, Traces, LQL, Settings
  - **Issue / Fix:** Surface a calm offline status pill when `!navigator.onLine` (reassuring users local log parsing keeps working). Fix `aria-label` on `#ver-mm` close button (`L17245`: `"Close config version history"`). Add explicit `aria-label` / `<label for>` to `#gantt-crit-chk`, `#gantt-zoom-slider`, `#tree-crit-chk`, `#compare-session`, and the `46` Settings inputs. Convert Traces KPI cards, filter chips, sort headers, and LQL `History:` pill from clickable `<div>` to `<button>`.
  - **Verify:** Playwright a11y audit reports `0` unlabeled visible inputs and `0` mislabeled close buttons.

### Batch 6 — Security Hardening (`Vibe 13, 17, 18` + `Sec 2.6, 5.2, 9.5`)
- [x] **Task 6.1: Fix DOM XSS in `renderMarkdown()` and `AI Insights` + `rel="noopener noreferrer"`** (`Vibe-17`, `Sec-5.2`) — `loglens.html:11764, 26957, 27037`
  - **Issue / Fix:** Validate link URLs in `UTILS.renderMarkdown()` to allow `https:`, `http:`, `mailto:`, `#`, or `/` only, and add `rel="noopener noreferrer"`. Escape `slow.thr` in `AI Insights` (`L26957`) and escape `ins.title` when writing `aria-label` (`L27037`).
  - **Verify:** `[x](javascript:alert(1))` renders plain text; thread named `<img src=x onerror=alert(1)>` renders escaped with zero script execution.
- [x] **Task 6.2: Eliminate main-thread `new Function(code)` & serialize-into-`onclick` handlers** (`P34`, `Sec-5.2`) — `loglens.html:17032, 17240, 17244, 19087, 30585`
  - **Issue / Fix:** Route `loadPlugin(code)` (`L30585`) exclusively through the Web Worker sandbox (`PLUGINS_WORKER_SRC`) with explicit user trust notice. Replace `PIN._render` (`L17032`) full-node `onclick` JSON with `data-pin-key="..."` + delegated `addEventListener` and a real `<button aria-label="Remove pin">`. Escape `S.cfg._meta.version` (`L17244`) and replace `VER.diff(${e.v}, ...)` (`L17240`) with `data-ver` delegated listener.
  - **Verify:** Malicious plugin cannot access `window`/`document`/`localStorage`; pin containing quotes or circular refs removes cleanly without console errors.
- [x] **Task 6.3: Guard `LJP.parse(xml)` against DTD/XXE/oversized XML & harden credentials storage** (`Vibe-18`, `Sec-2.6`, `Sec-9.5`, `Vibe-13`) — `loglens.html:11723, 12019, 19604, 20155, 20977, 23125, 24204-24220`
  - **Issue / Fix:** Reject XML > `2 MiB` or matching `/<!(DOCTYPE|ENTITY|ELEMENT|ATTLIST|NOTATION)\b/i` before `DOMParser`. Default credential fields (`ds-auth`, `ds-aws-key`, `ds-aws-secret`, `git-token`, `jira-webhook`) to `sessionStorage` with an explicit opt-in `"Remember in browser"` toggle + `"Clear Credentials"` button + `BroadcastChannel` wipe. Add explicit offline notice / opt-in or SRI `integrity` on `three.min.js`. Replace `Math.random()` IDs (`L11723, L22901`) with `crypto.randomUUID?.()` fallback.
  - **Verify:** XML containing `<!ENTITY` throws safe validation error; credentials clear across tabs on click.

### Batch 7 — Motion, Scroll Containment & Polish
- [x] **Task 7.1: Add `overscroll-behavior: contain` and `scrollbar-gutter: stable`** (`Craft #4`, `U10`) — modals, drawers, `.g-rows`, `#tree-scroll-wrap`, `#theme-picker-menu`
  - **Issue / Fix:** Prevent modal/drawer scroll bleed to background and stop layout jump when scrollbars toggle. Add `data-tooltip` wiring or remove orphaned root `tooltip.js`/`tooltip.css` if superseded.
  - **Verify:** Scrolling inside modals/menus never scrolls the underlying viewport.
- [x] **Task 7.2: Synchronize `dist/index.html`, run full Playwright suite, and update docs** (`AGENTS.md`) — `loglens.html`, `dist/index.html`, `tests/`
  - **Issue / Fix:** Sync `dist/index.html` (`npm run copy-assets`), add regression assertions for `Export ▾` enabled state, `renderMarkdown` XSS, `AI Insights` XSS, `LJP` DTD guard, and `countUp` exactness, then run `./run_tests.sh`.
  - **Verify:** Full pytest/Playwright regression suite passes (`116+` tests, `0` console errors).

---

## 4. Concrete `Before -> After` Code Diffs (`>=5` Real Audited Lines)

### Diff 1 — Markdown XSS & Reverse Tabnabbing (`loglens.html:11764`)
```diff
- .replace(/\[(.*?)\]\((.*?)\)/g, '<a href="$2" target="_blank" class="ann-link">$1</a>');
+ .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, rawUrl) => {
+   const ok = /^(https?:|mailto:|#|\/)/i.test(rawUrl.trim());
+   return ok
+     ? `<a href="${rawUrl.trim()}" target="_blank" rel="noopener noreferrer" class="ann-link">${label}</a>`
+     : label;
+ });
```

### Diff 2 — Stored DOM XSS in `AI Insights` + Grammar (`loglens.html:26957, 27009, 27030`)
```diff
- title: `Slowest thread: ${slow.thr}`,
+ title: `Slowest thread: ${esc(slow.thr)}`,
```
```diff
- desc: `${par.total} total events across ${par.threadCount} threads. Average ${Math.round(par.avgPerThread)} events/thread. Consider Swimlane view for concurrency analysis.`
+ desc: `${par.total} total ${par.total === 1 ? 'event' : 'events'} across ${par.threadCount} ${par.threadCount === 1 ? 'thread' : 'threads'}. Average ${Math.round(par.avgPerThread)} ${Math.round(par.avgPerThread) === 1 ? 'event' : 'events'}/thread. Consider Swimlane view for concurrency analysis.`
```
```diff
- AI Insights
- <span class="ai-badge">⚡ Heuristic</span>
+ Heuristic Insights
+ <span class="ai-badge">Deterministic</span>
```

### Diff 3 — Dead Header `Export ▾` Button (`loglens.html:32981-32985` / `UI.render()`)
```diff
  // Inside UI.render(trees, threads, stats)
+ const expMenuBtn = $('btn-exp-menu');
+ if (expMenuBtn) expMenuBtn.disabled = !(trees && Object.keys(trees).length > 0);
```

### Diff 4 — `PIN._render()` Inline JSON-in-`onclick` XSS & Circular-Ref Crash (`loglens.html:17026-17034`)
```diff
- list.innerHTML=[...this._pins.values()].map(({node:n})=>{
-   ...
-   <span style="cursor:pointer;color:var(--t4);font-size: 12px;" onclick="PIN.toggle(${JSON.stringify(n).replace(/"/g,'&quot;')})">✕</span>
+ list.innerHTML=[...this._pins.entries()].map(([k,{node:n}])=>{
+   ...
+   <button type="button" class="pin-rm" data-pin-key="${esc(k)}" aria-label="Remove pin ${esc(n.elementName||n.ruleName)}">✕</button>
  }).join('');
```
*(With one delegated `list.addEventListener('click', ...)` listener wired once in `PIN.init()`.)*

### Diff 5 — `LJP.parse(xml)` DTD / Billion-Laughs Guard (`loglens.html:12018-12020`)
```diff
  parse(xml){
+   if (typeof xml !== 'string' || xml.length > 2 * 1024 * 1024)
+     throw new Error('XML file exceeds 2 MB limit.');
+   if (/<!(DOCTYPE|ENTITY|ELEMENT|ATTLIST|NOTATION)\b/i.test(xml))
+     throw new Error('XML DTD/entity declarations are blocked for safety.');
    const doc=new DOMParser().parseFromString(xml,'application/xml');
```

### Diff 6 — Zero-Flash Theme Bootstrap (`loglens.html:2-8`) + Tooltip `(0,0)` Guard (`loglens.html:32941-32951`)
```diff
  <title>LogLens: Metadata-Driven Log Analyzer</title>
+ <script>(function(){try{var t=localStorage.getItem('ll-t')||'dark',m={nordic:'ivory',aurora:'dark',forest:'dark',crimson:'dark',solarized:'paper',light:'ivory'};t=m[t]||t;var tp=(t==='ivory'||t==='paper'||t==='blueprint')?'light':'dark';document.documentElement.dataset.theme=t;document.documentElement.dataset.themeType=tp;document.documentElement.style.colorScheme=tp;}catch(_){}})();</script>
  <style>
```
```diff
  position(x, y) {
    if (!this.el) return;
+   if (x <= 0 && y <= 0) { this.hide(); return; }
    const offset = 12;
-   let left = x + offset;
-   let top = y + offset;
+   let left = Math.max(8, x + offset);
+   let top = Math.max(8, y + offset);
    const rect = this.el.getBoundingClientRect();
    if (left + rect.width > window.innerWidth) left = Math.max(8, x - rect.width - offset);
    if (top + rect.height > window.innerHeight) top = Math.max(8, y - rect.height - offset);
```

### Diff 7 — Startup Toast Referencing Non-Existent `"New"` Button (`loglens.html:24317`)
```diff
- toast('LogLens ready — connect a config or click "New" to start.','info',4200);
+ toast('LogLens ready. Open a log file or try the demo to start.','info',4200);
```

---

## 5. Pre-Ship Acceptance Gates
- [x] 10 Vital States verified (`Export ▾` enabled on load, honest 3D empty state, exact Stats KPI counts, `navigator.onLine` status, in-app modals instead of `confirm()`/`prompt()`)
- [x] CWV & Motion (zero-flash `<head>` theme init, `color-scheme`, `overscroll-behavior: contain`, `scrollbar-gutter: stable`, `prefers-reduced-motion` instant counts, `#ll-tip` never strands at `(0,0)`)
- [x] Borders & Contrast (`--t0` defined, Ivory Waterfall bars `>=4.5:1`, dark checkboxes styled, `:focus-visible` preserved, `>=11px` floor)
- [x] Responsive (`1440px` Split toolbar unclipped, `375px` & `320px` clean reflow with `0` colliding footer text, mobile touch targets improved)
- [x] Security (`renderMarkdown` + `AI Insights` XSS closed, `loadPlugin` sandboxed in worker, `PIN` inline JSON removed, `LJP` DTD guard active, credentials moved out of default `localStorage`, SRI/opt-in on external scripts)
- [x] `dist/index.html` synced via `npm run copy-assets`, regression test suite passing (`116+` tests, `0` console errors), changes committed cleanly
