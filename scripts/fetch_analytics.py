#!/usr/bin/env python3
"""Седмичен анализ на трафика за https://vulkogaydarov.art/

Източници:
  * Google Search Console API (searchconsole v1) — service account,
    ключът се чете от ~/.config/vulko-analytics/gsc-sa.json (извън репото).
  * Cloudflare Analytics GraphQL API (по избор) — токенът се чете от
    ~/.config/vulko-analytics/config.env или от environment променливи.

Изход:
  * CSV файлове в reports/analytics/YYYY-MM-DD/ (в репото, .gitignored).
  * Markdown отчет на български в Obsidian vault-а (по подразбиране).

Никога не записва ключове/токени в репото и не променя сайта или build.py.
Виж scripts/ANALYTICS_SETUP.md за настройка.
"""
import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

DEFAULT_SITE_URL = "https://vulkogaydarov.art/"
DEFAULT_CONFIG_DIR = Path.home() / ".config" / "vulko-analytics"
DEFAULT_OBSIDIAN_DIR = Path(
    "/Users/georgigaydarov/Documents/Obsidian Vault/02_Vulko_Art/Analytics"
)
FOCUS_PAGES = ["/zala/", "/en/viewing-room/", "/atelie/", "/en/kids-studio/"]
REFERRER_GROUPS = [
    ("Google", ["google."]),
    ("Facebook", ["facebook.com", "fb.com", "l.facebook"]),
    ("Instagram", ["instagram."]),
    ("Threads", ["threads."]),
    ("X (Twitter)", ["twitter.com", "x.com"]),
    ("bing", ["bing.com"]),
    ("DuckDuckGo", ["duckduckgo."]),
    ("Yandex", ["yandex."]),
]


def parse_env_file(path):
    """Минимален .env парсър: KEY=VALUE редове, # коментари, опционални кавички."""
    out = {}
    if not path.exists():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        out[key] = val
    return out


def resolve_config(config_dir):
    """Environment променливите имат предимство пред config.env."""
    file_cfg = parse_env_file(config_dir / "config.env")

    def get(name, default=""):
        return os.environ.get(name) or file_cfg.get(name) or default

    return {
        "config_dir": config_dir,
        "key_path": config_dir / "gsc-sa.json",
        "env_path": config_dir / "config.env",
        "site_url": get("GSC_SITE_URL", DEFAULT_SITE_URL),
        "cf_token": get("CF_API_TOKEN"),
        "cf_account_id": get("CF_ACCOUNT_ID"),
        "cf_zone_id": get("CF_ZONE_ID"),
        "cf_site_tag": get("CF_WEB_ANALYTICS_SITE_TAG"),
    }


def check_perms(path, label, warnings):
    """Предупреждение, ако файлът не е точно 600."""
    if not path.exists():
        return
    mode = path.stat().st_mode & 0o777
    if mode != 0o600:
        warnings.append(
            f"{label} има права {oct(mode)} вместо 600 — изпълни: chmod 600 {path}"
        )


def compute_periods(days, today=None):
    """Текущ период и предходен равен период, с 2-дневно GSC забавяне."""
    today = today or date.today()
    end = today - timedelta(days=2)
    start = end - timedelta(days=days - 1)
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)
    return start, end, prev_start, prev_end


def fmt_num(n):
    return f"{int(round(n)):,}".replace(",", " ")


def fmt_pct(x):
    return f"{x * 100:.1f}%"


def weighted_position(rows):
    imp = sum(r.get("impressions", 0) for r in rows)
    if not imp:
        return None
    return sum(r.get("position", 0) * r.get("impressions", 0) for r in rows) / imp


def totals_from_daily(rows):
    clicks = sum(r.get("clicks", 0) for r in rows)
    impressions = sum(r.get("impressions", 0) for r in rows)
    return {
        "clicks": clicks,
        "impressions": impressions,
        "ctr": (clicks / impressions) if impressions else 0.0,
        "position": weighted_position(rows),
    }


# ---------------------------------------------------------------------------
# Google Search Console API
# ---------------------------------------------------------------------------

class GSCClient:
    def __init__(self, key_path, site_url):
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        creds = service_account.Credentials.from_service_account_file(
            str(key_path),
            scopes=["https://www.googleapis.com/auth/webmasters.readonly"],
        )
        self.service = build("searchconsole", "v1", credentials=creds, cache_discovery=False)
        self.site_url = site_url

    def query(self, body):
        resp = (
            self.service.searchanalytics()
            .query(siteUrl=self.site_url, body=body)
            .execute()
        )
        return resp.get("rows", []) or []

    def sitemap_status(self):
        resp = self.service.sitemaps().list(siteUrl=self.site_url).execute()
        out = []
        for item in resp.get("sitemap") or []:
            contents = item.get("contents") or []
            submitted = sum(int(c.get("submitted", 0) or 0) for c in contents)
            indexed = sum(int(c.get("indexed", 0) or 0) for c in contents)
            out.append(
                {
                    "path": item.get("path", ""),
                    "last_submitted": item.get("lastSubmitted", ""),
                    "warnings": item.get("warnings", 0),
                    "errors": item.get("errors", 0),
                    "submitted": submitted,
                    "indexed": indexed,
                }
            )
        return out


def _gsc_section(client, errors, name, body):
    try:
        return client.query(body)
    except Exception as exc:  # graceful fallback: секцията се отбелязва, не гърми
        errors.append({"section": name, "error": str(exc)[:300]})
        return []


def fetch_gsc(cfg, start, end, prev_start, prev_end):
    errors = []
    client = GSCClient(cfg["key_path"], cfg["site_url"])
    base = {"startDate": start.isoformat(), "endDate": end.isoformat(), "rowLimit": 1000}

    daily = _gsc_section(client, errors, "web daily", {**base, "type": "web", "dimensions": ["date"], "rowLimit": 5000})
    prev_daily = _gsc_section(
        client, errors, "web daily (prev)",
        {"startDate": prev_start.isoformat(), "endDate": prev_end.isoformat(),
         "type": "web", "dimensions": ["date"], "rowLimit": 5000},
    )
    queries = _gsc_section(client, errors, "web queries", {**base, "type": "web", "dimensions": ["query"]})
    pages = _gsc_section(client, errors, "web pages", {**base, "type": "web", "dimensions": ["page"]})
    countries = _gsc_section(client, errors, "web countries", {**base, "type": "web", "dimensions": ["country"], "rowLimit": 100})
    devices = _gsc_section(client, errors, "web devices", {**base, "type": "web", "dimensions": ["device"], "rowLimit": 20})
    images_pages = _gsc_section(client, errors, "image pages", {**base, "type": "image", "dimensions": ["page"], "rowLimit": 500})
    images_queries = _gsc_section(client, errors, "image queries", {**base, "type": "image", "dimensions": ["query"], "rowLimit": 500})
    lens_pages = _gsc_section(client, errors, "webMultimodal (Lens)", {**base, "type": "webMultimodal", "dimensions": ["page"], "rowLimit": 500})
    ai_pages = _gsc_section(
        client, errors, "generativeAi",
        {**base, "type": "web", "scope": "generativeAi", "dimensions": ["page"], "rowLimit": 500},
    )
    try:
        sitemap = client.sitemap_status()
    except Exception as exc:
        errors.append({"section": "sitemap", "error": str(exc)[:300]})
        sitemap = []

    def norm(rows, dim):
        return [
            {
                "key": (r.get("keys") or [""])[0],
                "clicks": r.get("clicks", 0),
                "impressions": r.get("impressions", 0),
                "ctr": r.get("ctr", 0),
                "position": r.get("position", 0),
            }
            for r in rows
        ]

    return {
        "status": "ok",
        "daily": norm(daily, "date"),
        "totals": totals_from_daily(daily),
        "prev_totals": totals_from_daily(prev_daily),
        "queries": norm(queries, "query"),
        "pages": norm(pages, "page"),
        "countries": norm(countries, "country"),
        "devices": norm(devices, "device"),
        "images_pages": norm(images_pages, "page"),
        "images_queries": norm(images_queries, "query"),
        "lens_pages": norm(lens_pages, "page"),
        "ai_pages": norm(ai_pages, "page"),
        "sitemap": sitemap,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Cloudflare Analytics (GraphQL API, опционално)
# ---------------------------------------------------------------------------

def cf_graphql(token, query):
    req = urllib.request.Request(
        "https://api.cloudflare.com/client/v4/graphql",
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:400] if exc.fp else ""
        raise RuntimeError(f"Cloudflare HTTP {exc.code}: {body}") from exc
    if payload.get("errors"):
        msgs = "; ".join(str(e.get("message", e)) for e in payload["errors"])
        raise RuntimeError(f"Cloudflare GraphQL: {msgs[:400]}")
    return payload.get("data") or {}


def _cf_try(errors, name, fn):
    try:
        return fn()
    except Exception as exc:
        errors.append({"section": name, "error": str(exc)[:300]})
        return None


def classify_referrer(host):
    h = (host or "").strip().lower()
    if not h or h in ("-", "none", "(none)"):
        return "Директен"
    for label, needles in REFERRER_GROUPS:
        if any(n in h for n in needles):
            return label
    return "Други"


def _cf_zone_daily(token, zone_id, start, end):
    """Zone httpRequests1dGroups: dimensions само date; sum.requests/pageViews/
    countryMap; uniq.uniques за уникални посетители. Връща (daily, countries)."""
    q = (
        'query { viewer { zones(filter: {zoneTag: "' + zone_id + '"}) { '
        f'httpRequests1dGroups(limit: 400, filter: {{date_geq: "{start}", date_leq: "{end}"}}) '
        "{ dimensions { date } sum { requests pageViews countryMap { clientCountryName requests } } uniq { uniques } }"
        " } } }"
    )
    data = cf_graphql(token, q)
    zones = ((data.get("viewer") or {}).get("zones")) or []
    if not zones:
        raise RuntimeError("Cloudflare не намери зона с този zoneTag (провери CF_ZONE_ID).")
    rows = zones[0].get("httpRequests1dGroups") or []
    daily = []
    countries = defaultdict(int)
    for r in rows:
        s = r.get("sum") or {}
        daily.append(
            {
                "key": (r.get("dimensions") or {}).get("date", ""),
                "requests": int(s.get("requests") or 0),
                "pageViews": int(s.get("pageViews") or 0),
                "visitors": int(((r.get("uniq") or {}).get("uniques")) or 0),
            }
        )
        for c in s.get("countryMap") or []:
            countries[c.get("clientCountryName", "")] += int(c.get("requests") or 0)
    countries_list = [
        {"key": k, "requests": v, "visitors": 0}
        for k, v in sorted(countries.items(), key=lambda kv: -kv[1])
    ]
    return daily, countries_list


def _cf_rum_groups(cfg, dim, start, end):
    """Account RUM pageload групи по едно измерение; sum.visits като заявки."""
    filt = f'date_geq: "{start}", date_leq: "{end}"'
    if cfg.get("cf_site_tag"):
        filt += f', siteTag: "{cfg["cf_site_tag"]}"'
    q = (
        'query { viewer { accounts(filter: {accountTag: "' + cfg["cf_account_id"] + '"}) { '
        f"rumPageloadEventsAdaptiveGroups(limit: 10000, filter: {{{filt}}}) "
        f"{{ dimensions {{ {dim} }} sum {{ visits }} }}"
        " } } }"
    )
    data = cf_graphql(cfg["cf_token"], q)
    accounts = ((data.get("viewer") or {}).get("accounts")) or []
    if not accounts:
        raise RuntimeError("Cloudflare не намери акаунт с този accountTag (провери CF_ACCOUNT_ID).")
    rows = accounts[0].get("rumPageloadEventsAdaptiveGroups") or []
    agg = defaultdict(int)
    for r in rows:
        key = (r.get("dimensions") or {}).get(dim, "") or ""
        agg[key] += int(((r.get("sum") or {}).get("visits")) or 0)
    return [
        {"key": k, "requests": v, "visitors": 0}
        for k, v in sorted(agg.items(), key=lambda kv: -kv[1])
    ]


def fetch_cf_zone(cfg, start, end, prev_start, prev_end):
    errors = []
    tok = cfg["cf_token"]

    daily_res = _cf_try(errors, "cloudflare daily", lambda: _cf_zone_daily(tok, cfg["cf_zone_id"], start.isoformat(), end.isoformat()))
    daily_rows, countries = daily_res if daily_res else ([], [])
    prev_res = _cf_try(errors, "cloudflare daily (prev)", lambda: _cf_zone_daily(tok, cfg["cf_zone_id"], prev_start.isoformat(), prev_end.isoformat()))
    prev_rows = prev_res[0] if prev_res else []

    pages, referrers = [], []
    if cfg.get("cf_account_id"):
        pages = _cf_try(errors, "cloudflare pages (RUM)", lambda: _cf_rum_groups(cfg, "requestPath", start.isoformat(), end.isoformat())) or []
        referrers_raw = _cf_try(errors, "cloudflare referrers (RUM)", lambda: _cf_rum_groups(cfg, "refererHost", start.isoformat(), end.isoformat())) or []
        grouped = defaultdict(int)
        for r in referrers_raw:
            grouped[classify_referrer(r["key"])] += r["requests"]
        referrers = [
            {"key": k, "requests": v}
            for k, v in sorted(grouped.items(), key=lambda kv: -kv[1])
        ]
    else:
        errors.append({"section": "cloudflare pages/referrers (RUM)",
                       "error": "Липсва CF_ACCOUNT_ID — RUM страниците/реферерите са пропуснати."})

    return {
        "status": "ok",
        "mode": "zone+rum",
        "daily": daily_rows,
        "totals": {
            "requests": sum(r["requests"] for r in daily_rows),
            "visitors": sum(r["visitors"] for r in daily_rows),
        },
        "prev_totals": {
            "requests": sum(r["requests"] for r in prev_rows),
            "visitors": sum(r["visitors"] for r in prev_rows),
        },
        "pages": pages,
        "countries": countries,
        "referrers": referrers,
        "errors": errors,
    }


def fetch_cf(cfg, start, end, prev_start, prev_end):
    """Зонен режим (тотали+държави от зоната, страници/реферери от RUM);
    account + Web Analytics site tag като резервен RUM режим."""
    if cfg.get("cf_zone_id"):
        return fetch_cf_zone(cfg, start, end, prev_start, prev_end)
    if cfg.get("cf_account_id"):
        errors = []
        pages = _cf_try(errors, "cloudflare pages (RUM)", lambda: _cf_rum_groups(cfg, "requestPath", start.isoformat(), end.isoformat())) or []
        referrers_raw = _cf_try(errors, "cloudflare referrers (RUM)", lambda: _cf_rum_groups(cfg, "refererHost", start.isoformat(), end.isoformat())) or []
        countries = _cf_try(errors, "cloudflare countries (RUM)", lambda: _cf_rum_groups(cfg, "countryName", start.isoformat(), end.isoformat())) or []
        grouped = defaultdict(int)
        for r in referrers_raw:
            grouped[classify_referrer(r["key"])] += r["requests"]
        total_visits = sum(r["requests"] for r in pages)
        return {
            "status": "ok" if (pages or referrers_raw or countries) else "error",
            "mode": "web-analytics-rum",
            "daily": [],
            "totals": {"requests": total_visits, "visitors": 0},
            "prev_totals": {"requests": 0, "visitors": 0},
            "pages": pages,
            "countries": countries,
            "referrers": [
                {"key": k, "requests": v}
                for k, v in sorted(grouped.items(), key=lambda kv: -kv[1])
            ],
            "referrers_note": "RUM режим: визити по страници/източници; уникалните посетители не са налични.",
            "errors": errors,
        }
    return {
        "status": "error", "mode": None,
        "errors": [{"section": "cloudflare", "error": "Липсва CF_ZONE_ID (или CF_ACCOUNT_ID) в config.env."}],
    }


# ---------------------------------------------------------------------------
# CSV експорти
# ---------------------------------------------------------------------------

def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    return path


def gsc_rows(rows):
    return [
        [r["key"], r["clicks"], r["impressions"], f"{r['ctr']:.4f}", f"{r['position']:.2f}"]
        for r in rows
    ]


def write_csvs(out_dir, gsc, cf):
    """Пише наличните CSV-та; връща списък със записаните пътища."""
    files = []
    hdr = ["ключ", "кликове", "импресии", "ctr", "позиция"]
    if gsc and gsc.get("status") == "ok":
        files.append(write_csv(out_dir / "gsc_queries.csv", hdr, gsc_rows(gsc["queries"])))
        files.append(write_csv(out_dir / "gsc_pages.csv", hdr, gsc_rows(gsc["pages"])))
        files.append(write_csv(out_dir / "gsc_images.csv", hdr, gsc_rows(gsc["images_pages"])))
    if cf and cf.get("status") == "ok":
        files.append(write_csv(
            out_dir / "cf_referrers.csv", ["източник", "заявки"],
            [[r["key"], r["requests"]] for r in cf["referrers"]],
        ))
        files.append(write_csv(
            out_dir / "cf_pages.csv", ["страница", "заявки", "уникални посетители"],
            [[r["key"], r["requests"], r.get("visitors", 0)] for r in cf["pages"]],
        ))
    return files


# ---------------------------------------------------------------------------
# Markdown отчет (български)
# ---------------------------------------------------------------------------

def md_table(headers, rows):
    if not rows:
        return "_Няма данни._\n"
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for r in rows:
        cells = [str(c).replace("|", "\\|").replace("\n", " ") for c in r]
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def delta_str(cur, prev):
    if prev is None:
        return ""
    d = cur - prev
    sign = "+" if d > 0 else ""
    pct = f" ({d / prev * 100:+.0f}%)" if prev else ""
    return f" ({sign}{fmt_num(d)}{pct})"


def gsc_table(rows, limit=25):
    return md_table(
        ["Ключ", "Кликове", "Импресии", "CTR", "Позиция"],
        [
            [r["key"], fmt_num(r["clicks"]), fmt_num(r["impressions"]), fmt_pct(r["ctr"]), f"{r['position']:.1f}"]
            for r in rows[:limit]
        ],
    )


def build_markdown(cfg, start, end, prev_start, prev_end, gsc, cf, notes, csv_files):
    today = date.today().isoformat()
    sources = []
    if gsc and gsc.get("status") == "ok":
        sources.append("google-search-console")
    if cf and cf.get("status") == "ok":
        sources.append("cloudflare")
    L = []
    L.append("---")
    L.append(f'title: "Analytics — vulkogaydarov.art — {today}"')
    L.append(f"date: {today}")
    L.append(f"site: {cfg['site_url']}")
    L.append(f"period_start: {start.isoformat()}")
    L.append(f"period_end: {end.isoformat()}")
    L.append(f"prev_period_start: {prev_start.isoformat()}")
    L.append(f"prev_period_end: {prev_end.isoformat()}")
    L.append("sources: [" + ", ".join(sources) + "]")
    L.append("generated_by: scripts/fetch_analytics.py")
    L.append("---")
    L.append("")
    L.append(f"# Analytics — vulkogaydarov.art — {today}")
    L.append("")
    L.append(
        f"Период: **{start} → {end}** (GSC данните са с 2-дневно забавяне). "
        f"Сравнение с предходния равен период: {prev_start} → {prev_end}."
    )
    L.append("")

    # Резюме
    L.append("## Резюме")
    L.append("")
    if gsc and gsc.get("status") == "ok":
        t, p = gsc["totals"], gsc["prev_totals"]
        pos_cur = f"{t['position']:.1f}" if t["position"] is not None else "—"
        pos_prev = f"{p['position']:.1f}" if p["position"] is not None else "—"
        L.append(
            f"- **GSC кликове:** {fmt_num(t['clicks'])}{delta_str(t['clicks'], p['clicks'])} · "
            f"**импресии:** {fmt_num(t['impressions'])}{delta_str(t['impressions'], p['impressions'])} · "
            f"**CTR:** {fmt_pct(t['ctr'])} · **средна позиция:** {pos_cur} (преди: {pos_prev})"
        )
    if cf and cf.get("status") == "ok":
        t, p = cf["totals"], cf.get("prev_totals") or {}
        L.append(
            f"- **Cloudflare заявки:** {fmt_num(t['requests'])}{delta_str(t['requests'], p.get('requests'))} · "
            f"**уникални посетители:** {fmt_num(t['visitors'])}{delta_str(t['visitors'], p.get('visitors'))}"
        )
    if not sources:
        L.append("- Няма конфигуриран източник на данни (виж бележките по-долу).")
    L.append("")

    if gsc and gsc.get("status") == "ok":
        L.append("## Google Search Console")
        L.append("")
        L.append("### Динамика по дни")
        L.append("")
        L.append(md_table(
            ["Дата", "Кликове", "Импресии", "CTR", "Позиция"],
            [[r["key"], fmt_num(r["clicks"]), fmt_num(r["impressions"]), fmt_pct(r["ctr"]), f"{r['position']:.1f}"] for r in gsc["daily"]],
        ))
        L.append("### Топ заявки")
        L.append("")
        L.append(gsc_table(gsc["queries"], 25))
        L.append("### Топ страници")
        L.append("")
        L.append(gsc_table(gsc["pages"], 25))
        if gsc["countries"]:
            L.append("### Държави (топ 10)")
            L.append("")
            L.append(gsc_table(gsc["countries"], 10))
        if gsc["devices"]:
            L.append("### Устройства")
            L.append("")
            L.append(gsc_table(gsc["devices"], 5))
        L.append("### Търсене по изображения")
        L.append("")
        L.append("Страници:")
        L.append("")
        L.append(gsc_table(gsc["images_pages"], 20))
        if gsc["images_queries"]:
            L.append("Заявки:")
            L.append("")
            L.append(gsc_table(gsc["images_queries"], 10))
        L.append("### Google Lens (webMultimodal)")
        L.append("")
        L.append(gsc_table(gsc["lens_pages"], 20) if gsc["lens_pages"] else "_Няма данни за Lens в този период._\n")
        L.append("### AI Overviews / AI Mode (generativeAi)")
        L.append("")
        L.append(gsc_table(gsc["ai_pages"], 20) if gsc["ai_pages"] else "_Няма данни за AI функции в този период._\n")
        L.append("### Sitemap статус")
        L.append("")
        if gsc["sitemap"]:
            L.append(md_table(
                ["URL", "Подадени", "Индексирани", "Предупреждения", "Грешки", "Последно подаване"],
                [[s["path"], fmt_num(s["submitted"]), fmt_num(s["indexed"]), s["warnings"], s["errors"], s["last_submitted"]] for s in gsc["sitemap"]],
            ))
        else:
            L.append("_Няма данни за sitemap._\n")

    if cf and cf.get("status") == "ok":
        L.append("## Cloudflare Analytics")
        L.append("")
        if cf["referrers"]:
            L.append("### Източници на трафик")
            L.append("")
            L.append(md_table(
                ["Източник", "Заявки"],
                [[r["key"], fmt_num(r["requests"])] for r in cf["referrers"]],
            ))
        elif cf.get("referrers_note"):
            L.append(f"_{cf['referrers_note']}_\n")
        if cf["pages"]:
            L.append("### Топ страници")
            L.append("")
            L.append(md_table(
                ["Страница", "Заявки", "Уникални посетители"],
                [[r["key"], fmt_num(r["requests"]), fmt_num(r.get("visitors", 0))] for r in cf["pages"][:25]],
            ))
            by_path = {r["key"]: r for r in cf["pages"]}
            L.append("Фокусни страници:")
            L.append("")
            L.append(md_table(
                ["Страница", "Заявки", "Уникални посетители"],
                [[p, fmt_num(by_path[p]["requests"]) if p in by_path else "0", fmt_num(by_path[p].get("visitors", 0)) if p in by_path else "0"] for p in FOCUS_PAGES],
            ))
        if cf["countries"]:
            L.append("### Държави (топ 10)")
            L.append("")
            L.append(md_table(
                ["Държава", "Заявки", "Уникални посетители"],
                [[r["key"], fmt_num(r["requests"]), fmt_num(r.get("visitors", 0))] for r in cf["countries"][:10]],
            ))

    L.append("## Бележки и липсващи данни")
    L.append("")
    if notes:
        for n in notes:
            L.append(f"- {n}")
    else:
        L.append("- Всички източници са налични, без грешки.")
    for src_name, src in (("GSC", gsc), ("Cloudflare", cf)):
        if src and src.get("errors"):
            for e in src["errors"]:
                L.append(f"- {src_name} / {e['section']}: {e['error']}")
    L.append("")
    if csv_files:
        L.append("## CSV файлове")
        L.append("")
        for f in csv_files:
            L.append(f"- `{f}`")
        L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# --check-setup и main
# ---------------------------------------------------------------------------

def check_setup(cfg, warnings):
    import importlib.util

    problems = []
    ok_any = False
    print("== Проверка на настройката ==")
    for mod in ("googleapiclient.discovery", "google.oauth2.service_account", "requests"):
        ok = importlib.util.find_spec(mod.split(".")[0]) is not None
        print(f"Библиотека {mod}: {'OK' if ok else 'ЛИПСВА (pip install -r scripts/requirements-analytics.txt)'}")
        if not ok:
            problems.append(f"Липсва библиотека за {mod}.")
    print(f"GSC ключ ({cfg['key_path']}): {'намерен' if cfg['key_path'].exists() else 'ЛИПСВА'}")
    print(f"Config файл ({cfg['env_path']}): {'намерен' if cfg['env_path'].exists() else 'липсва (използват се environment променливи/подразбирания)'}")
    for w in warnings:
        print(f"ПРЕДУПРЕЖДЕНИЕ: {w}")
    print(f"GSC_SITE_URL: {cfg['site_url']}")
    print(f"Cloudflare токен: {'зададен' if cfg['cf_token'] else 'не е зададен'} · "
          f"ZONE: {'зададен' if cfg['cf_zone_id'] else 'не е зададен'} · "
          f"ACCOUNT: {'зададен' if cfg['cf_account_id'] else 'не е зададен'} · "
          f"WEB_ANALYTICS_SITE_TAG: {'зададен' if cfg['cf_site_tag'] else 'не е зададен'}")

    if cfg["key_path"].exists():
        try:
            client = GSCClient(cfg["key_path"], cfg["site_url"])
            sites = client.service.sites().list().execute()
            entries = sites.get("siteEntry") or []
            urls = [e.get("siteUrl") for e in entries]
            print(f"GSC тестова заявка: OK ({len(entries)} property; този сайт: {cfg['site_url'] in urls})")
            ok_any = True
        except Exception as exc:
            problems.append(f"GSC тестовата заявка се провали: {str(exc)[:250]}")
            print(f"GSC тестова заявка: ПРОВАЛ — {str(exc)[:250]}")
    else:
        problems.append(f"Липсва GSC ключ: {cfg['key_path']} (виж scripts/ANALYTICS_SETUP.md).")

    if cfg["cf_token"]:
        try:
            req = urllib.request.Request(
                "https://api.cloudflare.com/client/v4/zones?per_page=1",
                headers={"Authorization": f"Bearer {cfg['cf_token']}"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                print(f"Cloudflare тестова заявка: OK (HTTP {resp.status})")
            ok_any = True
        except Exception as exc:
            problems.append(f"Cloudflare тестовата заявка се провали: {str(exc)[:250]}")
            print(f"Cloudflare тестова заявка: ПРОВАЛ — {str(exc)[:250]}")
    else:
        print("Cloudflare: пропуска се (няма CF_API_TOKEN) — отчетът ще работи само с GSC.")

    if problems:
        print("\nПроблеми за оправяне:")
        for p in problems:
            print(f" - {p}")
    print("Проверка завършена. Не са писани никакви отчетни файлове.")
    return 0 if ok_any else 2


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Седмичен GSC + Cloudflare отчет за vulkogaydarov.art (без commit; ключовете са извън репото)."
    )
    parser.add_argument("--days", type=int, default=7, help="Период в дни (по подразбиране 7; напр. 28 или 90).")
    parser.add_argument("--check-setup", action="store_true",
                        help="Валидира библиотеки, конфигурация, права 600 и прави леки тестови заявки. Без отчетни файлове.")
    parser.add_argument("--no-obsidian", action="store_true", help="Не записва Markdown отчета в Obsidian.")
    parser.add_argument("--csv-only", action="store_true", help="Записва само CSV файлове (без Markdown/Obsidian).")
    parser.add_argument("--config-dir", type=Path, default=DEFAULT_CONFIG_DIR,
                        help=f"Директория с gsc-sa.json и config.env (по подразбиране {DEFAULT_CONFIG_DIR}).")
    parser.add_argument("--obsidian-dir", type=Path, default=DEFAULT_OBSIDIAN_DIR,
                        help="Папка за Markdown отчетите в Obsidian.")
    args = parser.parse_args(argv)

    if args.days < 1 or args.days > 500:
        parser.error("--days трябва да е между 1 и 500")

    cfg = resolve_config(args.config_dir)
    warnings = []
    check_perms(cfg["key_path"], "GSC ключ (gsc-sa.json)", warnings)
    check_perms(cfg["env_path"], "config.env", warnings)
    for w in warnings:
        print(f"ПРЕДУПРЕЖДЕНИЕ: {w}", file=sys.stderr)

    if args.check_setup:
        return check_setup(cfg, warnings)

    start, end, prev_start, prev_end = compute_periods(args.days)
    notes = list(warnings)
    gsc = None
    cf = None

    if cfg["key_path"].exists():
        try:
            gsc = fetch_gsc(cfg, start, end, prev_start, prev_end)
            print(f"GSC: {gsc['totals']['clicks']} клика, {gsc['totals']['impressions']} импресии за {start} → {end}")
        except Exception as exc:
            notes.append(f"Google Search Console е недостъпен: {str(exc)[:300]}")
            print(f"GSC грешка: {exc}", file=sys.stderr)
    else:
        notes.append(
            f"Липсва GSC ключ ({cfg['key_path']}) — GSC частта е пропусната. "
            "Виж scripts/ANALYTICS_SETUP.md."
        )

    if cfg["cf_token"] and (cfg["cf_zone_id"] or (cfg["cf_account_id"] and cfg["cf_site_tag"])):
        try:
            cf = fetch_cf(cfg, start, end, prev_start, prev_end)
            if cf.get("status") == "ok":
                print(f"Cloudflare: {cf['totals']['requests']} заявки, {cf['totals']['visitors']} уникални посетители")
            else:
                notes.append("Cloudflare върна грешка — виж секцията с грешки в отчета.")
        except Exception as exc:
            notes.append(f"Cloudflare е недостъпен: {str(exc)[:300]}")
            print(f"Cloudflare грешка: {exc}", file=sys.stderr)
    elif cfg["cf_token"]:
        notes.append("Cloudflare токенът е зададен, но липсва CF_ZONE_ID (или CF_ACCOUNT_ID + CF_WEB_ANALYTICS_SITE_TAG) — пропуска се.")
    else:
        notes.append("Cloudflare не е настроен (няма CF_API_TOKEN) — пропуска се; отчетът работи само с наличните източници.")

    repo_root = Path(__file__).resolve().parent.parent
    out_dir = repo_root / "reports" / "analytics" / end.isoformat()
    csv_files = write_csvs(out_dir, gsc, cf) if (gsc or cf) else []
    for f in csv_files:
        print(f"CSV: {f}")

    write_md = not (args.no_obsidian or args.csv_only)
    if write_md:
        md = build_markdown(cfg, start, end, prev_start, prev_end, gsc, cf, notes, csv_files)
        args.obsidian_dir.mkdir(parents=True, exist_ok=True)
        md_path = args.obsidian_dir / f"{end.isoformat()}_Analytics.md"
        md_path.write_text(md, encoding="utf-8")
        print(f"Отчет: {md_path}")

    any_ok = (gsc and gsc.get("status") == "ok") or (cf and cf.get("status") == "ok")
    if not any_ok:
        print(
            "Няма работещ източник на данни. Настрой GSC ключ и/или Cloudflare токен "
            "(виж scripts/ANALYTICS_SETUP.md) и пусни: python3 scripts/fetch_analytics.py --check-setup",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())



