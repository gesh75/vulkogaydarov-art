# Вълко Гайдаров — vulkogaydarov.art

Това е изходният код на сайта [vulkogaydarov.art](https://vulkogaydarov.art) – архивът на художника Вълко Гайдаров. Сайтът е статичен и се сглобява от Python генератор, след което се качва като Cloudflare Worker със статични файлове.

Репото е частно. Живият сайт се деплойва само от Mac-а на Георги / оторизирана среда, след като Георги Гайдаров одобри промените. Не деплойвайте към продукционния Worker от друго място.

This is the source of [vulkogaydarov.art](https://vulkogaydarov.art), the archive site of the painter Vulko Gaydarov. It is a static site built by a Python generator and deployed as a Cloudflare Worker with static assets.

The repository is private. The live site is deployed only from Georgi's Mac / an authorized environment, after Georgi Gaydarov approves the changes. Do not deploy to the production Worker from elsewhere.

## Структура / Layout

- `build.py` — генератор на българския сайт / Bulgarian site generator
- `build_en.py`, `en_data.py` — английската версия / English version
- `src/` — шаблони, стилове, шрифтове / templates, styles, fonts
- `data/` — данни за картини, преса и критици / paintings, press and critics data
- `texts/` — преписи на пресата / press transcriptions
- `assets-base/img/` — постоянни уеб изображения (картини, сканове, OG) / permanent web images (paintings, scans, OG)
- `assets-extra/img/` — допълнителни/нови изображения, наслагват се отгоре / extra images, layered on top
- `images.py` — генерира уеб изображения от външни оригинали / builds web images from external originals
- `wrangler.launch.jsonc` — продукционен Worker `vulko-gaydarov-archive`
- `wrangler.jsonc` — отделен preview Worker, не е живият сайт / separate preview Worker, not the live site

## Сглобяване / Build

```bash
python3 build.py --mode launch --out dist-launch --site-url https://vulkogaydarov.art --gsc-token pkK0jA9WK-k_bTISHaqFVAJCGOHN3iQKrUOPG0ZLE_Q
```

Липсващ английски превод се отпечатва като `MISSING-EN`.

A missing English translation is printed as `MISSING-EN`.

Уеб изображенията са в `assets-base/img/` и `assets-extra/img/` и при билд се копират към изходната папка. Ако `assets-base/img` липсва, генераторът използва локалния кеш `dist/img`, когато го има. Оригиналните сканове с висока резолюция не са в това репо, а в архива на сайта (`vulko-archive/originals-picks` и `vulko-library/pages` в backup архива).

Web images live in `assets-base/img/` and `assets-extra/img/` and are copied into the build output. If `assets-base/img` is absent, the generator falls back to the local `dist/img` cache when it exists. Original high-resolution scans are not in this repository; they are stored in the archive backup (`vulko-archive/originals-picks` and `vulko-library/pages`).

## Деплой / Deploy

```bash
npx wrangler deploy -c wrangler.launch.jsonc
```

Това качва Worker-а `vulko-gaydarov-archive` със статичните файлове от `dist-launch`. Командата се изпълнява само от Mac-а на Георги / оторизирана среда, след одобрение от Георги. Удостоверения за Cloudflare не се пазят в репото.

This deploys the `vulko-gaydarov-archive` Worker with the static files from `dist-launch`. The command is run only from Georgi's Mac / an authorized environment, after Georgi approves. Cloudflare credentials are not stored in this repository.
