# Agent Learnings — `vulkogaydarov.art`

## ⚡ Quick-Scan Invariants

- **Launch Build & Deploy (Mac)**:
  ```bash
  cd /Users/georgigaydarov/Projects/vulkogaydarov-art && rm -rf dist-launch && /opt/homebrew/bin/python3.14 build.py --mode launch --out dist-launch --site-url https://vulkogaydarov.art --gsc-token pkK0jA9WK-k_bTISHaqFVAJCGOHN3iQKrUOPG0ZLE_Q
  (source ~/.secrets/cloudflare.env && cd /Users/georgigaydarov/Projects/vulkogaydarov-art && npx --yes wrangler deploy -c wrangler.launch.jsonc)
  ```
  - Use `/opt/homebrew/bin/python3.14` (`Pillow 12.2.0`, `numpy 2.4.4`, `scipy 1.17.1`; `cv2`/`skimage` are not installed).
  - `pkK0jA9WK-k_bTISHaqFVAJCGOHN3iQKrUOPG0ZLE_Q` is a **public HTML meta verification token** (not a secret) and MUST always be passed on launch builds so Google Search Console verification never drops.
  - `~/.secrets/cloudflare.env` (`chmod 600`) holds `CLOUDFLARE_API_TOKEN`: source only inside a subshell `(...)`; **NEVER** print, echo, log, or commit its value.
- **Strict CSP, Minifier & Asset Hygiene**:
  - CSP (`_headers`) is `script-src 'self' https://static.cloudflareinsights.com` and `img-src 'self' data:` (no `blob:`). Keep **0** inline non-LD `<script>` tags across all generated HTML pages.
  - `_min_js()` strips `/* ... */` blocks via regex; avoid `/*` inside JS strings or regex literals.
  - Every `/img/` reference in HTML `src`/`data-full` must carry a content hash via `imgv()`. Run `chmod 644` on newly added `assets-extra/img/` files before deploying.
  - Pre-deploy verification: `node --check src/app.js && node --check src/viewing-room.js && node --check src/kids-studio.js && /opt/homebrew/bin/python3.14 scripts/validate_build.py --dir dist-launch --check-img-hashes`.
- **Cloudflare Worker & Zone Hardening**:
  - `wrangler.launch.jsonc` must keep `"workers_dev": false` and `"preview_urls": false` so `vulko-gaydarov-archive.geshfinance.workers.dev` stays HTTP 404 (prevents duplicate indexing).
  - Zone `vulkogaydarov.art` (`47f76f5fbf4de7ac390b32804c22e803`, account `ca1d6e4fa56b0d058771075b3d173916`): Registrar `auto_renew: true`, `locked: true` (expires `2027-11-10`), `ssl: strict`, `min_tls_version: 1.2`, `early_hints: on`, DNSSEC enabled, Email Routing active (`info@vulkogaydarov.art` → `georgy75@gmail.com`).
- **Static Asset Cache-Busting**:
  - `_headers` marks `/assets/*` and `/img/*` as `immutable` (1 year). Every new or modified static asset (including `/assets/gallery-data.json?v={GDV}`) MUST include a content-hash query string (`imgv()` / `ver()` / `GDV`).
- **Public Web Art Protection (Variant A)**:
  - `_protect_web_art()` in `build.py` (cached in gitignored `.web-img-cache/`) transforms only `dist-launch/img/a/*-full.webp` (`<=1200px`) and `*-1000.webp` (`<=1000px`) at `WebP q=80`, adds inset bottom-right `© vulkogaydarov.art` watermark + pure-ASCII EXIF (`33432` Copyright / `315` Artist), sets `srcset` to `1200w`, and scopes zoom cap (`fit*1.55`), hidden `100%` button, `.vz-foot` notice, and drag/contextmenu blocks strictly to `/img/a/`. Masters in `assets-base/`/`assets-extra/` and press scans in `/img/s/` (`3200w`, `100%` zoom) MUST remain untouched.
- **Current Live Design, Navigation & Sitemap (`e74a137`, `2026-12-27`)**:
  - Light "Sunny Watercolour" palette (`#FCFBF9`, `#EEF3F5`, `#235375`, `#C2762B`), `theme-color="#FCFBF9"`, local upright + italic WOFF2 fonts (`Source Serif 4`, `Cormorant Garamond`, `Inter`) with `font-feature-settings: "locl" 0`.
  - 7-item single-row desktop nav (`КАРТИНИ`, `ВИРТУАЛНА ЗАЛА`, `ГАЛЕРИЯ СМОЛЯН`, `БИОГРАФИЯ`, `ИЗЛОЖБИ`, `ПРЕСА`, `АРХИВ ▾`; mobile drawer switches at `<= 1040px`).
  - Live catalog: **`2358`** URLs in `sitemap.xml`, **`991`** artworks + `p0396`, **`156`** press items (`1968–2024`), 6 bilingual theme pages, `/zala/` + `/en/viewing-room/` (35 works, 4 guitar pieces), `/atelie/` + `/en/kids-studio/` (12 normalized illustrator outlines, Tap-to-fill region map, A4 print), `/kontakt/` + `/en/contact/`, `/mesta/` + `/en/places/`, `/yubiley-2027/` + `/en/90th-anniversary/`.
  - Keep `"selected pictures/"` untracked locally (do NOT stage/commit).
- **Obsidian Multi-Agent Hub**:
  - Log every action, deploy SHA, Worker Version ID, and idea at the top of `/Users/georgigaydarov/Documents/Obsidian Vault/02_Vulko_Art/Action_Log_and_Ideas.md` (and keep `Overview.md` + `Repos/vulkogaydarov-art.md` synced). Keep personal iCloud `Obsidian/Вълко` strictly read-only.
- **EN/BG Build Parity & Git Hygiene**:
  - `build_en.py` is `exec()`'d by `build.py`; mirror any title/slug format changes in `build_en.py` and `_gd_te()` so `MISSING-EN` remains `0`.
  - After every build, verify: `MISSING-EN: 0`, zero `XXXX` titles, `node --check src/app.js`, and progressive gallery HTML stays compact (~50 KB, first 48 works SSR + `gallery-data.json`).
  - `build.py` may touch `data/lqip-cache.json`; run `git checkout -- data/lqip-cache.json` before committing unrelated changes.
- **Canonical Biographical & Archive Facts**:
  - Born **27.01.1937** (Devin) → **90th Anniversary / 90 години on 27.01.2027** (NEVER "Centennial").
  - Died **7.02.2009** in Sofia; buried **9.02.2009** in Devin.
  - Smolyan Art Gallery: founding **1964**, curator **from 1 July 1964**, director **1971–2003** (unified per Georgi decision 22.12.2026: SBH 1973, curator from 1964, director 1971–2003, BG+EN authored pages; variants no longer presented there), international plein-airs **1981–1998** (18 editions, 180 artists, 26 countries).
  - All library press scans credited to **РБ „Николай Вранчев“ – Смолян**.
  - Vl. Rilski painting (`738ffb3a`) is NOT by Vulko — belongs in `/kolekciya/`.
  - YouTube channel `UCYi4FE1b-arrIQo_4w691Nw`: „Родопа планина и художникът“ (2006, `https://youtu.be/43bSoKUvy8g`) and TV Evrocom studio episode (2.08.2008, `https://youtu.be/CXpR4arbDiI`).
- **Frozen / Deferred Boundaries**:
  - Frozen until 2027: life chronology edits, SBH membership unified at **1973** per Georgi decision 22.12.2026 (authored BG+EN pages present no variants; primary press texts remain translated as written), chronology document reminders.
  - Deferred: item **№109** (do not raise).
- **Operations Boundaries**:
  - Gmail tracking (RB Smolyan & State Archive): **read-only + drafts only** — never send or delete without Georgi's explicit "да".
  - FB/IG packages (`MUSE-PACKAGE` with verified `pXXXX` IDs): save monthly packages in Drive folder `Grok box backup 2026-11-26` (`1doER6Ij7EixxnfjRO00Aj4bgtE7y_j-s`); Georgi approves; **MuSe** schedules in Meta Business Suite.

---

## Learnings Log

### [2026-11-26] [Deploy/SEO] Missing Google Search Console verification tag on launch deploys
- **Mistake / Failure Mode**: Earlier production deploys dropped `<meta name="google-site-verification" ...>` from live HTML.
- **Root Cause**: `build.py` only injects the verification meta tag when `--gsc-token` is explicitly passed on the CLI.
- **Anti-Pattern**: Running `python3 build.py --mode launch --out dist-launch --site-url https://vulkogaydarov.art` without `--gsc-token`.
- **Better Way / Correct Solution**: Always include `--gsc-token pkK0jA9WK-k_bTISHaqFVAJCGOHN3iQKrUOPG0ZLE_Q` in every launch build command and verify the meta tag is present in `dist-launch/index.html` and live HTML after deploy.

### [2026-11-26] [Build/Catalog] Incomplete roman() produced 432 broken "XXXX" titles
- **Mistake / Failure Mode**: Series numbering beyond 39 rendered corrupted strings like `Есенен пейзаж (XXXXXXXXXXXXXIII)` across 432 painting pages and titles.
- **Root Cause**: `roman()` in `build.py` only handled symbols up to `X`/`IX`/`V`/`IV`/`I` and lacked `L` (50) and `C` (100), so large series counts concatenated repeated `X`s.
- **Anti-Pattern**: Using partial Roman numeral conversion or Roman numerals for large unnamed series groups (>5 works).
- **Better Way / Correct Solution**: Support `C`/`XC`/`L`/`XL` in `roman()`, use `(№ XXXX)` / `(No. XXXX)` for buckets larger than 5 works, mirror the format in `build_en.py` (`TITLES` + `_gd_te()`), and assert zero `XXXX` substrings in `dist-launch/` after every build.

### [2026-11-26] [Build/UX] Static same[:4] related works repeated the same 4 paintings across hundreds of pages
- **Mistake / Failure Mode**: Hundreds of artwork detail pages showed the exact same 4 "related works" (`0001, 0005, 0009, 0010`).
- **Root Cause**: `related_works()` sliced `same[:4]` in fixed catalog order without motif matching or deterministic per-artwork rotation.
- **Anti-Pattern**: Taking `candidates[:4]` from an unshuffled list sorted by painting ID.
- **Better Way / Correct Solution**: Match by `art_motif()` first, rank deterministically per source artwork ID via SHA-256 hash, and pick diverse motif/year neighbors.

### [2026-11-26] [Performance/Gallery] 857 KB monolithic /kartini/ HTML reduced to ~52 KB via progressive loading
- **Mistake / Failure Mode**: Initial HTML payload for `/kartini/` (~857 KB) and `/en/paintings/` (~827 KB) embedded all 984 artwork cards inline, hurting TTFB, parse time, and mobile memory.
- **Root Cause**: Server-rendering every catalog card on the initial route instead of paginating/hydrating from cacheable JSON.
- **Anti-Pattern**: Rendering ~1,000 image cards directly into a single static HTML document without a cache-busted JSON data payload.
- **Better Way / Correct Solution**: Server-render the first 48 works (~52 KB HTML) and load `/assets/gallery-data.json?v={GDV}` (~257 KB, 984 items) progressively via `src/app.js` ("Покажи още 48" / "Покажи всички", search, sort, genre/album filters).

### [2026-11-26] [Cloudflare/Wrangler] Omitting workers_dev: false risks re-enabling duplicate workers.dev host
- **Mistake / Failure Mode**: `vulko-gaydarov-archive.geshfinance.workers.dev` could become live again on a fresh `wrangler deploy`, creating duplicate SEO indexing alongside `vulkogaydarov.art`.
- **Root Cause**: `wrangler.launch.jsonc` omitted `"workers_dev": false` and `"preview_urls": false`, relying only on dashboard toggles.
- **Anti-Pattern**: Leaving `workers_dev` / `preview_urls` unset in Wrangler config and assuming prior dashboard state persists across deploys.
- **Better Way / Correct Solution**: Explicitly set `"workers_dev": false` and `"preview_urls": false` in `wrangler.launch.jsonc`, and verify `https://vulko-gaydarov-archive.geshfinance.workers.dev/` returns HTTP 404 post-deploy.

### [2026-11-26] [Cloudflare/Email Routing] Pre-existing apex "v=spf1 -all" conflicts with Email Routing DNS setup
- **Mistake / Failure Mode**: Enabling Cloudflare Email Routing (`POST /zones/{zoneId}/email/routing/dns`) conflicts if the zone apex already has a restrictive `"v=spf1 -all"` TXT record.
- **Root Cause**: Email domains cannot have two separate `v=spf1` TXT records on the apex; Cloudflare needs to publish `"v=spf1 include:_spf.mx.cloudflare.net ~all"`.
- **Anti-Pattern**: Calling Email Routing DNS setup without checking/removing a manual `"v=spf1 -all"` TXT record first, or wiping an unrelated `send.` subdomain SPF record.
- **Better Way / Correct Solution**: Inspect apex TXT records first, remove `"v=spf1 -all"` on the apex, then enable Cloudflare Email Routing so MX (`route1/2/3.mx.cloudflare.net`), DKIM, and Cloudflare's SPF record apply cleanly while keeping `_dmarc` intact.

### [2026-11-26] [Python/Build] Backslash inside Python f-string expression raises SyntaxError
- **Mistake / Failure Mode**: Writing an inline dict key lookup inside an expression in `build.py` (like `f"... {urllib.parse.quote(f'... {a[\"title\"]}')}"`) threw a Python `SyntaxError`.
- **Root Cause**: Python versions prior to 3.12 forbid backslashes inside `{...}` f-string expression blocks.
- **Anti-Pattern**: Nesting escaped quotes (`\"...\"`) inside an f-string expression.
- **Better Way / Correct Solution**: Compute intermediate values on separate lines (e.g., `inq_sub = urllib.parse.quote(...)`) before interpolating into HTML f-strings.

### [2026-11-26] [Data/Press] items.json max(YRS) is 2019 vs spravka 37/2026 range 1968–2026
- **Mistake / Failure Mode**: A post-build test assumed `2019` would disappear from `/izlozhbi/` after removing hardcoded years, causing a false failure.
- **Root Cause**: Across the 124 scanned items currently in `data/items.json`, `max(YRS)` is genuinely `2019` (library bibliography `spravka 37/2026` spans 1968–2026, including unscanned 2022/2024 items `#138` and `#139`).
- **Anti-Pattern**: Hardcoding end years (`2019` or `2026`) into scanned-press assertions or page copy without distinguishing scanned `items.json` from the full library bibliography.
- **Better Way / Correct Solution**: Keep dynamic `{RANGE_TO}` / `{min(YRS)} to {max(YRS)}` derived from `items.json` so counts and ranges automatically reflect newly added scans accurately.

### [2026-11-26] [Shell/Zsh] Unquoted ? in gh api URLs fails with zsh glob error
- **Mistake / Failure Mode**: Running `gh api repos/.../trees/HEAD?recursive=1` unquoted in zsh aborted with `zsh: no matches found`.
- **Root Cause**: Zsh treats `?` as a filename glob wildcard when unquoted.
- **Anti-Pattern**: Passing unquoted URLs with `?` query parameters in zsh commands.
- **Better Way / Correct Solution**: Always wrap URLs containing `?` in single quotes: `gh api 'repos/.../trees/HEAD?recursive=1'`.

### [2026-11-29] [Build/Images] Non-ASCII © in Pillow EXIF tag 33432 encodes as "?"
- **Mistake / Failure Mode**: Passing `'© Estate of Vulko Gaydarov / vulkogaydarov.art'` into Pillow `Image.Exif()[33432]` silently encoded `©` as `'?'`.
- **Root Cause**: Standard EXIF tag `33432` (`Copyright`) is an ASCII field, so Pillow replaces non-ASCII characters when serializing EXIF bytes for WebP.
- **Anti-Pattern**: Putting Unicode symbols (`©`, Cyrillic, en-dashes) into EXIF ASCII tags `33432` or `315`.
- **Better Way / Correct Solution**: Always write pure ASCII `'Copyright (c) Estate of Vulko Gaydarov / vulkogaydarov.art'` for EXIF `33432` and `'Vulko Gaydarov (1937-2009)'` for `315`, and keep `©` only on TrueType-rendered canvas watermarks.

### [2026-11-29] [Build/Protection] Protecting public artwork without harming archival masters or press scan readability
- **Mistake / Failure Mode**: Serving full `2400–2817px` painting WebPs publicly exposes print/calendar-grade files, whereas mutating repo images or disabling `100%` zoom globally would harm future museum print masters or break newspaper scan legibility.
- **Root Cause**: Painting files (`/img/a/`) and archival newspaper scans (`/img/s/`) share the lightbox viewer (`openVZ` in `src/app.js`), and repo masters (`assets-base/` / `assets-extra/`) must stay untouched for paid prints and the 2027 album.
- **Anti-Pattern**: Overwriting source WebPs in `assets-base/`/`assets-extra/`, or removing `100%` zoom and full resolution for `/img/s/`.
- **Better Way / Correct Solution**: Run `_protect_web_art()` inside `build.py` solely on `dist-launch/img/a/*-full.webp` (`<=1200px`) and `*-1000.webp` (`<=1000px`) using per-file `.sig` sidecar caching in gitignored `.web-img-cache/` before `imgv()` hashing, and gate `100%` hiding, `fit*1.55` zoom cap, `.vz-foot` notice, and `contextmenu`/`dragstart` blocks strictly on `(url || "").includes("/img/a/")`.

### [2026-12-27] [Typography/Cyrillic] Bulgarian locl feature renders upright Source Serif 4 as italic-like glyphs
- **Mistake / Failure Mode**: Body text on Biography, Press, Exhibitions, and Hero appeared slanted/cursive despite `font-style: normal`.
- **Root Cause**: OpenType Bulgarian localized forms (`locl`) substitute upright Cyrillic lowercase glyphs with cursive-style forms in `Source Serif 4`, and missing separate upright/italic WOFF2 subsets compounded the mismatch.
- **Anti-Pattern**: Relying on browser default `font-feature-settings` for Cyrillic `Source Serif 4` or bundling only a single variable/italic font file.
- **Better Way / Correct Solution**: Host separate upright and italic local WOFF2 files in `src/fonts/` and apply `font-feature-settings: "locl" 0;` on `body` in `src/style.css`.

### [2026-12-27] [Build/EN] Raw EN.TITLES.get(a['title']) misses dynamic Roman-numeral suffixes
- **Mistake / Failure Mode**: On `/en/kids-studio/`, `VG-9615` displayed untranslated Bulgarian `Цветя (III)` instead of `Flowers (III)`.
- **Root Cause**: `build.py` used `EN.TITLES.get(t_bg, t_bg)` directly, which cannot match titles carrying dynamic Roman-numeral suffixes like `(III)`.
- **Anti-Pattern**: Looking up `a['title']` directly in `EN.TITLES` inside new page builders.
- **Better Way / Correct Solution**: Always call `title_en(a)` so base titles translate cleanly via `EN.TITLES` while preserving dynamic suffixes.

### [2026-12-27] [Viewing Room/WAAPI] Convex clampStage kinks cause EDGE-GAP; optimistic musicOn causes false pressed flash
- **Mistake / Failure Mode**: Linearly interpolating Ken Burns keyframes across viewport-cover thresholds left 4–18 px edge gaps; toggling `musicOn = true` before `audio.play()` resolved flashed the active state on blocked autoplay; focused buttons swallowed `Space`.
- **Root Cause**: `maxTx(s) = max(0, (boxW*s - stageW)/2)` has a convex kink at `s = stageW / boxW`; browser autoplay rejection happened asynchronously after UI update; native `<button>` click handlers kept focus and consumed `Space`.
- **Anti-Pattern**: Interpolating camera keyframes without crossing knots, setting `aria-pressed="true"` optimistically before `play()` resolves, or skipping `Space` pause when `tag === "BUTTON"`.
- **Better Way / Correct Solution**: Insert exact crossing knots via `crossUs()` and `sStart = 0.90` fallback when `maxSafe < 1.14`; set `musicOn = true` and show `.vr-credit` only inside `play().then(...)`; call `btn.blur()` on pointer clicks inside `.vr-bar`/`.vr-top` and allow global `Space` pause except inside `INPUT`/`TEXTAREA`/`SELECT`.

### [2026-12-27] [Kids' Studio/Canvas] Int32Array region map with hidden 2 px closing + 2-pass bleed beats naive flood-fill
- **Mistake / Failure Mode**: Naive per-click flood-fill can leak through 1–2 px gaps in hand-drawn outlines and leaves white anti-aliasing halos along black borders.
- **Root Cause**: Anti-aliased line pixels act as partial barriers, and thickening visible lines degrades print aesthetics.
- **Anti-Pattern**: Running raw pixel flood-fill on unsealed lines or mutating visible `#ks-lines` to plug gaps.
- **Better Way / Correct Solution**: Run `scripts/normalize_coloring_pages.py` (`#FFFFFF`/`#181A1C`, `~1600 px`, closed `3 px` frame, `chmod 644`), build a one-time `Int32Array` connected-components map on a hidden `2 px`-closed barrier copy in `src/kids-studio.js`, cache per-region bounding boxes for instant desktop hover previews (`alpha ~0.24`), snap taps within `5 px`, and apply a 2-pass 8-neighbor under-line bleed on fill.

### [2026-12-27] [Cloudflare/Deploy] Transient 2–3 s edge 404 on brand-new routes immediately after wrangler deploy
- **Mistake / Failure Mode**: Checking `/zala/` seconds after `wrangler deploy` returned HTTP 404 on the first request, then stabilized at `HTTP/2 200` 2 seconds later.
- **Root Cause**: Brief global edge asset propagation right after uploading new static routes.
- **Anti-Pattern**: Failing a deploy verification script on the first instant 404 for a newly added route without a short retry.
- **Better Way / Correct Solution**: Retry new routes once or twice after a `3 s` delay in live verification scripts (keeping `workers.dev` HTTP 404 unretried).
