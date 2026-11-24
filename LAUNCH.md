# Вълко Гайдаров – архив v3 (ЧЕРНОВА, не е публикуван)

Папка: /workspace/vulko-site-v3 · пускане локално: `cd dist && python3 -m http.server 8765`
- `build.py` – генератор (данни/текстове от /workspace/vulko-archive-site, непроменени). `python3 build.py` → dist/ (preview: noindex + banner); `python3 build.py --mode launch --out dist-launch --site-url https://ДОМЕЙН` → без noindex, robots с Allow + Sitemap.
- `images.py` – WebP (480/1000/full), скан 700/1400/3200, OG 1200×630; оригинали от vulko-archive/originals-picks и vulko-library/pages. `card_thumbs.py` – картинки за карти.
- `wrangler.jsonc` – ОТДЕЛЕН preview Worker `vulko-gaydarov-archive-preview` (production `vulko-gaydarov-archive` не се пипа).
- Одит: audit/ (Lighthouse JSON, audit_result.json), screenshots/before|after.

## Preview deploy (само с одобрение/вход на Георги; чернова, noindex)
`cd /workspace/vulko-site-v3 && npx wrangler deploy` (изисква Cloudflare вход – не е правено).

## Launch checklist (всичко чака одобрение на Георги)
1. Решение: домейн (вж. по-долу); права за публикуване на пълния текст на вестниците (РБ Смолян / издания).
2. OCR текстовете №36, 56, 116 и 137 са преписани по скановете (10.11.2026), статус „проверен“, индексират се и са в sitemap.
3. Потвърждаване на: смърт 7.02.2009 София (Wikipedia notes сочат 9.02/Девин като REPORTED), директор 1964 vs 1971, sameAs линкове (facebook.com/vulkoart, instagram.com/art_vulko).
4. `python3 build.py --mode launch --out dist-launch --site-url https://<домейн>` и deploy на dist-launch към production Worker (или ново име), добавяне на custom domain в Cloudflare (Workers → Settings → Domains → Add custom domain; създава DNS запис – ПРОМЯНА НА DNS, само с одобрение).
5. Редирект от старото workers.dev към новия домейн (по избор) – старите `/#/doc/ID` линкове се пренасочват от app.js само на същия хост.
6. Google Search Console (с Google вход на Георги): URL-prefix property https://<домейн>/ → метод „HTML tag“ → build с `--gsc-token <токен>` (токенът е публичен мета таг, не е тайна) → Verify → Sitemaps → `sitemap.xml` → URL Inspection на `/` и 2–3 картини → Request indexing. (Domain property иска DNS TXT на geshfinance.com – промяна на DNS.)
7. Бинг: импорт от GSC (по желание). Social: FB Sharing Debugger за /, /kartini/0001/ и /presa/rb-smolyan-120/.
8. Пост-проверка: robots.txt, sitemap.xml (139 URL), view-source без noindex, Lighthouse.


## ОБНОВЛЕНИЕ 10.11.2026 (решения на Георги)
- Данни/текстове вече се четат от /workspace/vulko-site-v3/data и /texts (копия; оригиналната папка не е пипана).
- Launch build (без noindex/банер, robots Allow + Sitemap, canonical = домейн):
  `cd /workspace/vulko-site-v3 && python3 build.py --mode launch --out dist-launch --site-url https://vulkogaydarov.art`
  (домейнът е един флаг или env `SITE_URL`; workers.dev fallback: `--site-url https://vulko-gaydarov-archive.geshfinance.workers.dev`)
- Deploy (изисква Cloudflare вход, НЕ е изпълнявано): `cd /workspace/vulko-site-v3 && npx wrangler deploy -c wrangler.launch.jsonc` (Worker `vulko-gaydarov-archive`, assets ./dist-launch). Custom domain: разкоментирайте `routes` в wrangler.launch.jsonc или Workers → Settings → Domains.
- GSC: след deploy – URL-prefix `https://<домейн>/`, HTML tag: `python3 build.py --mode launch --out dist-launch --site-url … --gsc-token <токен>`, пак deploy, Verify, Sitemaps → sitemap.xml.
