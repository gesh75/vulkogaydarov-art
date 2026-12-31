#!/usr/bin/env python3
"""Заобикаляне на бъга „Failed to add user: email not found“ в GSC UI.

Service Account ключът стои извън репото (~/.config/vulko-analytics/gsc-sa.json).
Скриптът:
  token   — генерира DNS_TXT верификационен токен за vulkogaydarov.art
            (Google Site Verification API, scope siteverification).
  verify  — проверява TXT записа през dig, потвърждава собствеността
            (sites().insert), добавя property-тата в Search Console API
            (scope webmasters) и прави тестова 7-дневна заявка.

Никога не отпечатва съдържанието на ключа. Без git commit.
"""
import argparse
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

KEY_PATH = Path.home() / ".config" / "vulko-analytics" / "gsc-sa.json"
DOMAIN = "vulkogaydarov.art"
SITE_BODY = {"site": {"type": "INET_DOMAIN", "identifier": DOMAIN}}


def build(api, version, scope):
    from google.oauth2 import service_account
    from googleapiclient.discovery import build as gbuild

    creds = service_account.Credentials.from_service_account_file(str(KEY_PATH), scopes=[scope])
    return gbuild(api, version, credentials=creds, cache_discovery=False)


def get_token():
    api = build("siteverification", "v1", "https://www.googleapis.com/auth/siteverification")
    resp = api.webResource().getToken(
        body={**SITE_BODY, "verificationMethod": "DNS_TXT"}
    ).execute()
    return resp.get("token", "")


def cmd_token():
    token = get_token()
    print("Добави този TXT запис в Cloudflare DNS (нов запис, не трий старите):")
    print("  Type:  TXT")
    print("  Name:  @")
    print("  Content:")
    print(token)
    print("След добавяне и разпространение (обикновено минути) пусни: verify")
    return 0


def dig_txt():
    try:
        out = subprocess.run(
            ["dig", "+short", "TXT", DOMAIN, "@1.1.1.1"],
            capture_output=True, text=True, timeout=30,
        )
        return (out.stdout or "") + (out.stderr or "")
    except Exception as exc:
        return f"(dig грешка: {exc})"


def cmd_verify():
    token = get_token()
    dig_out = dig_txt()
    print("DIG TXT резултат:")
    print(dig_out.strip() or "(празно)")
    if token not in dig_out:
        print("TXT записът все още не се вижда. Изчакай разпространение и пусни verify отново.")
        return 2
    print("TXT записът е видим. Потвърждавам собствеността…")

    sv = build("siteverification", "v1", "https://www.googleapis.com/auth/siteverification")
    try:
        resp = sv.webResource().insert(body=SITE_BODY, verificationMethod="DNS_TXT").execute()
        print("Верификация OK:", json.dumps(resp)[:300])
    except Exception as exc:
        print(f"Верификацията върна грешка (може вече да е верифицирано): {str(exc)[:300]}")

    gsc = build("searchconsole", "v1", "https://www.googleapis.com/auth/webmasters")
    for prop in (f"https://{DOMAIN}/", f"sc-domain:{DOMAIN}"):
        try:
            gsc.sites().add(siteUrl=prop).execute()
            print(f"sites().add OK: {prop}")
        except Exception as exc:
            print(f"sites().add за {prop}: {str(exc)[:250]}")

    sites = gsc.sites().list().execute()
    entries = sites.get("siteEntry") or []
    print("Property-та на акаунта:")
    for e in entries:
        print(f"  {e.get('siteUrl')}  permission={e.get('permissionLevel')}")

    end = date.today() - timedelta(days=2)
    start = end - timedelta(days=6)
    body = {
        "startDate": start.isoformat(), "endDate": end.isoformat(),
        "type": "web", "dimensions": ["page"], "rowLimit": 5,
    }
    for e in entries:
        prop = e.get("siteUrl")
        if prop not in (f"https://{DOMAIN}/", f"sc-domain:{DOMAIN}"):
            continue
        try:
            rows = gsc.searchanalytics().query(siteUrl=prop, body=body).execute().get("rows", []) or []
            print(f"Тест query за {prop} ({start} → {end}): {len(rows)} реда")
            for r in rows:
                print(f"  clicks={r.get('clicks')} impressions={r.get('impressions')} "
                      f"position={r.get('position')} page={(r.get('keys') or [''])[0]}")
        except Exception as exc:
            print(f"Тест query за {prop} се провали: {str(exc)[:300]}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="GSC верификация на Service Account през Site Verification API (Вариант 1).")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("token", help="Генерира DNS_TXT токен за Cloudflare.")
    sub.add_parser("verify", help="Проверява TXT през dig, верифицира и регистрира property-тата.")
    args = parser.parse_args()
    if not KEY_PATH.exists():
        print(f"Липсва ключ: {KEY_PATH}", file=sys.stderr)
        return 2
    return cmd_token() if args.cmd == "token" else cmd_verify()


if __name__ == "__main__":
    sys.exit(main())
