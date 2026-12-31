# Настройка: седмичен аналитичен отчет за vulkogaydarov.art

Скриптът `scripts/fetch_analytics.py` сваля данни от **Google Search Console API**
и (по избор) **Cloudflare Analytics GraphQL API**, пише CSV файлове в
`reports/analytics/YYYY-MM-DD/` (локално, в `.gitignore`) и Markdown отчет на
български в Obsidian:

`/Users/georgigaydarov/Documents/Obsidian Vault/02_Vulko_Art/Analytics/YYYY-MM-DD_Analytics.md`

**Ключовете никога не се пазят в репото.** Всичко чувствително стои в
`~/.config/vulko-analytics/`.

## 1. Google Cloud Service Account + Search Console

1. Влез в [console.cloud.google.com](https://console.cloud.google.com), създай/избери проект.
2. **APIs & Services → Library** → потърси и **Enable** „Google Search Console API“.
3. **IAM & Admin → Service Accounts → Create service account**
   (напр. име `gsc-reader`, без роли в проекта — само за API достъп).
4. Отвори новия акаунт → **Keys → Add key → Create new key → JSON** → изтегли файла.
5. Премести файла извън репото и му сложи строги права:

   ```bash
   mkdir -p ~/.config/vulko-analytics
   mv ~/Downloads/<изтегления-ключ>.json ~/.config/vulko-analytics/gsc-sa.json
   chmod 600 ~/.config/vulko-analytics/gsc-sa.json
   ```

6. Копирай имейла на акаунта (`gsc-reader@<проект>.iam.gserviceaccount.com`).
7. В **Google Search Console** за `https://vulkogaydarov.art/`:
   **Settings → Users and permissions → Add user** → добави service account
   имейла с роля **Restricted** (само четене).

> Сайтът е URL-prefix property, затова `siteUrl` в заявките трябва да е точно
> `https://vulkogaydarov.art/` (с наклонената черта в края) — така е настроено
> по подразбиране в скрипта.

## 2. Cloudflare API токен (по избор)

1. [dash.cloudflare.com](https://dash.cloudflare.com) → **My Profile → API Tokens → Create Token**.
2. Шаблон **Read analytics** (или права: Account Analytics Read + Zone Analytics Read) за зоната на сайта.
3. Вземи **Zone ID** на зоната `vulkogaydarov.art` (Overview на зоната) или
   **Account ID** + Web Analytics **site tag** (ако ползваш RUM без зона).
4. Сложи токена и ID-тата в `config.env` (виж по-долу). Токенът не се изпраща никъде другаде.

## 3. Конфигурация (`~/.config/vulko-analytics/config.env`)

```bash
touch ~/.config/vulko-analytics/config.env
chmod 600 ~/.config/vulko-analytics/config.env
```

Съдържание (пример; попълни само нужните редове):

```dotenv
GSC_SITE_URL=https://vulkogaydarov.art/
CF_API_TOKEN=
CF_ACCOUNT_ID=
CF_ZONE_ID=
CF_WEB_ANALYTICS_SITE_TAG=
```

Environment променливите (`export CF_API_TOKEN=...`) имат предимство пред файла.
Скриптът предупреждава при старт, ако `gsc-sa.json` или `config.env` нямат права `600`.

## 4. Инсталация и ръчно пускане

```bash
cd /Users/georgigaydarov/Projects/vulkogaydarov-art
python3 -m venv .venv-analytics        # еднократно
source .venv-analytics/bin/activate
pip install -r scripts/requirements-analytics.txt

python3 scripts/fetch_analytics.py --check-setup   # валидация, без отчетни файлове
python3 scripts/fetch_analytics.py                 # последните 7 дни + сравнение с предходните 7
python3 scripts/fetch_analytics.py --days 28       # или 90
python3 scripts/fetch_analytics.py --days 28 --csv-only
python3 scripts/fetch_analytics.py --no-obsidian   # само CSV
```

Ако липсва GSC ключ или Cloudflare токен, скриптът **не гърми**: изпълнява
наличния източник и ясно отбелязва в отчета какво липсва. Lens
(`webMultimodal`), AI Overviews (`scope: generativeAi`) и sitemap статусът се
извличат с graceful fallback на секция.

## 5. Седмично пускане през launchd (по избор)

Създаваш `~/Library/LaunchAgents/com.vulko.analytics-weekly.plist`
(пътищата за venv и репото се попълват според твоята машина):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.vulko.analytics-weekly</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/georgigaydarov/Projects/vulkogaydarov-art/.venv-analytics/bin/python3</string>
    <string>/Users/georgigaydarov/Projects/vulkogaydarov-art/scripts/fetch_analytics.py</string>
    <string>--days</string><string>7</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>8</integer><key>Minute</key><integer>15</integer></dict>
  <key>StandardOutPath</key><string>/tmp/vulko-analytics.log</string>
  <key>StandardErrorPath</key><string>/tmp/vulko-analytics.err.log</string>
</dict>
</plist>
```

```bash
launchctl load ~/Library/LaunchAgents/com.vulko.analytics-weekly.plist
launchctl list | grep vulko.analytics   # проверка
# ръчно пробно пускане:
launchctl start com.vulko.analytics-weekly
```

## 6. Чести проблеми

- **403 / „user does not have sufficient permission“** в GSC: service account
  имейлът още не е добавен в Search Console (стъпка 1.7) или добавянето не е
  с роля Restricted за точния property `https://vulkogaydarov.art/`.
- **`siteUrl` грешка**: property-то е URL-prefix — трябва точно
  `https://vulkogaydarov.art/` с наклонена черта.
- **Cloudflare GraphQL грешка за поле**: схемата на `httpRequests1dGroups`
  се опитва с варианти (`sum`/`sums`, имена на измерения); ако всички се
  провалят, секцията се отбелязва в отчета с точната грешка, без да спира
  останалите данни.
- **Празен отчет**: GSC данни идват с ~2 дни забавяне; скриптът ползва период,
  завършващ 2 дни преди днес.
