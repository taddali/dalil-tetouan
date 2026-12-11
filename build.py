#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مولّد موقع «دليل تطوان» — صفحات ثابتة حقيقية.

المدخلات : places.csv + config.json + garde.json + assets/
المخرجات : site/  (صفحة لكل نشاط، صفحات التصنيفات، العروض، الحراسة، سياسة البيانات، sitemap، 404)
           و calls_this_week.txt (قائمة الاتصال الأسبوعية، لا تُنشر)

بلا أي مكتبة خارجية. Python 3.8+.
    python build.py                 # بناء عادي
    python build.py --local         # معاينة محلية (روابط نسبية)
    python build.py --today 2026-12-11
"""
import argparse
import csv
import datetime as dt
import html
import json
import re
import hashlib
import hmac
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site"
ASSETS = ROOT / "assets"
MARKER = ".generated-by-build-py"

DEFAULT_CFG = {
    "site_name": "دليل تطوان",
    "tagline": "أنشطة وخدمات مدينة تطوان",
    "home_title": "دليل تطوان — أنشطة وخدمات مدينة تطوان",
    "home_intro": "",
    "base_url": "https://taddali.github.io/dalil-tetouan",
    "theme_color": "#0c2a42",
    "contact_whatsapp": "",
    "contact_email": "",
    "stale_after_days": 90,
    "weekly_call_budget": 9,
    "counter_endpoint": "",
    "counter_key": "",
    "numbers_secret": "",
    "garde_phone": "",
    "garde_phone_display": "",
    "categories": [],
}

DAYS = [("mon", "الاثنين"), ("tue", "الثلاثاء"), ("wed", "الأربعاء"),
        ("thu", "الخميس"), ("fri", "الجمعة"), ("sat", "السبت"), ("sun", "الأحد")]

# ------------------------------------------------------------------ أدوات

def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def norm_ar(s):
    s = (s or "").lower()
    s = re.sub(r"[\u064B-\u0652\u0640]", "", s)
    s = re.sub(r"[\u0623\u0625\u0622]", "\u0627", s)
    return s.replace("\u0629", "\u0647").replace("\u0649", "\u064A")


def ma_phone(raw):
    d = re.sub(r"\D", "", raw or "")
    if d.startswith("00"):
        d = d[2:]
    if d.startswith("212") and len(d) == 12:
        return d
    if d.startswith("0") and len(d) == 10:
        return "212" + d[1:]
    return None


def intl_phone(p):
    d = ma_phone(p)
    if not d:
        return p or ""
    return "0" + d[3:6] + " " + d[6:8] + " " + d[8:10] + " " + d[10:12] + " " + d[12:]


def tel_href(p):
    return "tel:" + re.sub(r"[^\d+]", "", p or "")


def wa_href(p, text=""):
    d = ma_phone(p) or ""
    q = "?text=" + quote_plus(text) if text else ""
    return "https://wa.me/" + d + q


def quote_plus(s):
    from urllib.parse import quote
    return quote(s, safe="")


def parse_date(s):
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s.strip())
    except ValueError:
        return None


def ltr(v, nw=False):
    cls = ' class="nw"' if nw else ""
    return '<bdi dir="ltr"%s>%s</bdi>' % (cls, esc(v))


ICONS = {
    "pin": '<path d="M12 21s7-6.3 7-11a7 7 0 1 0-14 0c0 4.7 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "phone": '<path d="M6.2 3h2.9l1.9 4.7-2.2 1.4a12.4 12.4 0 0 0 5.7 5.7l1.4-2.2L20.6 15v2.8a2.2 2.2 0 0 1-2.4 2.2A17.2 17.2 0 0 1 4 5.4 2.2 2.2 0 0 1 6.2 3z"/>',
    "wa": '<path d="M12 3.2a8.8 8.8 0 0 0-7.5 13.4L3.2 21l4.5-1.2A8.8 8.8 0 1 0 12 3.2z"/><path d="M8.9 8.7c.3-.6 1-.6 1.2 0l.6 1.4-.8 1a5.2 5.2 0 0 0 2.2 2.2l1-.8 1.4.6c.6.3.6 1 0 1.2-1.6.8-3.4 0-4.8-1.4s-2.2-3.2-1.4-4.8z"/>',
    "clock": '<circle cx="12" cy="12" r="8.6"/><path d="M12 7.4V12l3.4 2"/>',
    "search": '<circle cx="10.8" cy="10.8" r="6.8"/><path d="M20 20l-4.4-4.4"/>',
    "globe": '<circle cx="12" cy="12" r="8.6"/><path d="M3.4 12h17.2M12 3.4c2.4 2.4 2.4 14.8 0 17.2M12 3.4c-2.4 2.4-2.4 14.8 0 17.2"/>',
    "arrow": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    "check": '<path d="M20 6.5L9.2 17.3 4 12.1"/>',
    "star": '<path d="M12 3.4l2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1L3.2 9.8l6.1-.9z"/>',
    "shield": '<path d="M12 3.2l7 2.6v6c0 4.3-3 7.3-7 9-4-1.7-7-4.7-7-9v-6z"/><path d="M9 12.2l2.2 2.2 4-4.2"/>',
    "coffee": '<path d="M4 9h11v5.5A4.5 4.5 0 0 1 10.5 19h-2A4.5 4.5 0 0 1 4 14.5z"/><path d="M15 10.6h2.1a2.3 2.3 0 0 1 0 4.6H15"/><path d="M4.6 21h11"/><path d="M8 6.4c0-1 1-1.3 1-2.4M11.4 6.4c0-1 1-1.3 1-2.4"/>',
    "pharmacy": '<rect x="4.2" y="4.2" width="15.6" height="15.6" rx="4.4"/><path d="M12 8.3v7.4M8.3 12h7.4"/>',
    "health": '<path d="M6.4 3v4a3 3 0 0 0 6 0V3"/><path d="M9.4 10v3.6a5.6 5.6 0 0 0 5.6 5.6 4 4 0 0 0 4-4v-2.6"/><circle cx="19" cy="10.4" r="2"/>',
    "hotel": '<path d="M3.4 19V8.6"/><path d="M3.4 15h17.2v4"/><path d="M20.6 19v-3.6a3 3 0 0 0-3-3h-6.4V15"/><circle cx="7.6" cy="12.4" r="1.8"/>',
    "shops": '<path d="M5.2 8h13.6l-1.1 11.1a1.7 1.7 0 0 1-1.7 1.5H8a1.7 1.7 0 0 1-1.7-1.5z"/><path d="M9 8V6.4a3 3 0 0 1 6 0V8"/>',
    "services": '<path d="M14.6 4.2a4.6 4.6 0 0 0-5.9 5.9L3.6 15.2a2 2 0 0 0 0 2.8l1.4 1.4a2 2 0 0 0 2.8 0l5.1-5.1a4.6 4.6 0 0 0 5.9-5.9l-2.8 2.8-2.6-.7-.7-2.6z"/>',
    "crafts": '<path d="M13 3l8 8-2.5 2.5-8-8z"/><path d="M10.5 5.5L3 13v3.5h3.5L14 8.9"/>',
    "education": '<path d="M3 8.6L12 4l9 4.6-9 4.5z"/><path d="M6.6 10.9V16c0 1.7 2.4 3 5.4 3s5.4-1.3 5.4-3v-5.1"/><path d="M21 9.2v4.6"/>',
    "beauty": '<circle cx="7" cy="7" r="2.6"/><circle cx="7" cy="17" r="2.6"/><path d="M9 8.8L20 18M9 15.2L20 6"/>',
    "auto": '<path d="M6 16l1.6-5.4A2.4 2.4 0 0 1 9.9 9h4.2a2.4 2.4 0 0 1 2.3 1.6L18 16"/><path d="M4 16h16"/><circle cx="8" cy="17.6" r="1.7"/><circle cx="16" cy="17.6" r="1.7"/>',
    "sport": '<path d="M4 9.2v5.6M20 9.2v5.6M7.2 7.6v8.8M16.8 7.6v8.8M7.2 12h9.6"/>',
    "tech": '<rect x="3" y="5.4" width="18" height="11.2" rx="2.2"/><path d="M9 20h6M12 16.6V20"/><path d="M8 9.4h4M8 12.4h8"/>',
    "shop": '<path d="M5.2 8h13.6l-1.1 11.1a1.7 1.7 0 0 1-1.7 1.5H8a1.7 1.7 0 0 1-1.7-1.5z"/><path d="M9 8V6.4a3 3 0 0 1 6 0V8"/>',
}


def icon(name, cls=""):
    p = ICONS.get(name) or ICONS["pin"]
    c = ' class="%s"' % cls if cls else ""
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"%s>%s</svg>' % (c, p))


BRAND_MARK = """<svg class="brand-mark" viewBox="0 0 40 40" aria-hidden="true">
<rect width="40" height="40" rx="11" fill="currentColor"/>
<g fill="none" stroke="#f8f6f2" stroke-width="1.25" stroke-linejoin="round" opacity=".92">
<rect x="10.5" y="10.5" width="19" height="19" rx="1.5"/>
<rect x="10.5" y="10.5" width="19" height="19" rx="1.5" transform="rotate(45 20 20)"/></g>
<path d="M16.4 25.6v-4.3a3.6 3.6 0 0 1 7.2 0v4.3" fill="none" stroke="#c99a3f" stroke-width="1.7" stroke-linecap="round"/></svg>"""

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'%3E"
           "%3Crect width='40' height='40' rx='11' fill='%230c2a42'/%3E%3Cg fill='none' stroke='%23f8f6f2' "
           "stroke-width='1.6'%3E%3Crect x='10.5' y='10.5' width='19' height='19' rx='1.5'/%3E"
           "%3Crect x='10.5' y='10.5' width='19' height='19' rx='1.5' transform='rotate(45 20 20)'/%3E%3C/g%3E"
           "%3Cpath d='M16.4 25.6v-4.3a3.6 3.6 0 0 1 7.2 0v4.3' fill='none' stroke='%23c99a3f' stroke-width='2' "
           "stroke-linecap='round'/%3E%3C/svg%3E")


# ------------------------------------------------------------------ البيانات

def load_places(cfg, today, warn):
    src = ROOT / "places.csv"
    if not src.exists():
        sys.exit("places.csv غير موجود بجانب build.py")
    cat_by_name = {norm_ar(c["name"]): c for c in cfg["categories"]}
    places, seen = [], set()
    with open(src, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        cols = [c.strip() for c in (reader.fieldnames or [])]
        for c in ("id", "name_ar", "publish"):
            if c not in cols:
                sys.exit("العمود الإلزامي غير موجود: " + c)
        for n, raw in enumerate(reader, start=2):
            r = {}
            for k, v in raw.items():
                if k is None:
                    continue
                r[k.strip()] = v.strip() if isinstance(v, str) else ""
            if r.get("publish", "").lower() != "yes":
                continue
            pid = r.get("id", "")
            where = "سطر %d (%s)" % (n, pid or "؟")
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", pid):
                warn(where + ": المعرّف id غير صالح — تم تجاهل السطر")
                continue
            if pid in seen:
                warn(where + ": المعرّف مكرر — تم تجاهل السطر")
                continue
            if not r.get("name_ar"):
                warn(where + ": الاسم name_ar فارغ — تم تجاهل السطر")
                continue
            seen.add(pid)

            p = {k: r.get(k, "") for k in (
                "name_ar", "category", "neighborhood", "address", "phone", "whatsapp",
                "hours", "price_note", "notes", "source", "offer_text", "sub", "website", "desc")}
            p["id"] = pid
            p["sponsored"] = r.get("sponsored", "").lower() == "yes"
            raws = [x.strip() for x in re.split(r"[/\u060C,|\n\r]+", p["phone"] or "") if x.strip()]
            p["phones"] = [x for x in raws if ma_phone(x)]
            p["tel"] = ma_phone(p["phones"][0]) if p["phones"] else None
            if raws and not p["phones"]:
                warn(where + ": رقم الهاتف غير مفهوم (" + p["phone"] + ") — لن يظهر زر الاتصال")
            p["wa"] = ma_phone(p["whatsapp"])
            p["cat"] = cat_by_name.get(norm_ar(p["category"]))
            if p["cat"] is None:
                warn(where + ": تصنيف غير معروف (" + p["category"] + ") — يظهر في «خدمات»")
                p["cat"] = {"slug": "services", "name": "خدمات", "icon": "services"}

            p["hours_json"] = None
            if r.get("hours_json"):
                try:
                    h = json.loads(r["hours_json"])
                    if isinstance(h, dict) and h:
                        p["hours_json"] = h
                except ValueError:
                    warn(where + ": hours_json غير صالح — تم تجاهله")

            vt = (r.get("verification", "") or "none").lower()
            vd = parse_date(r.get("verified_date", ""))
            if vt not in ("human", "auto", "none"):
                warn(where + ": قيمة verification غير معروفة (" + vt + ") — اعتُبر غير متحقق منه")
                vt = "none"
            if vt != "none":
                if vd is None:
                    warn(where + ": verification=" + vt + " بلا verified_date صالح — اعتُبر غير متحقق منه")
                    vt = "none"
                elif vd > today:
                    warn(where + ": تاريخ التحقق في المستقبل — اعتُبر غير متحقق منه")
                    vt = "none"
            if vt == "human" and not p["source"]:
                warn(where + ": تحقق بشري بلا مصدر source — خُفِّض إلى «لم يُتحقق منه بعد»")
                vt = "none"
            if vt == "none":
                vd = None
            p["vtype"], p["vdate"] = vt, vd
            p["age"] = (today - vd).days if vd else None
            p["stale"] = vd is not None and p["age"] > cfg["stale_after_days"]

            od = parse_date(r.get("offer_until", ""))
            p["offer"] = p["offer_text"]
            p["offer_until"] = od
            if p["offer"] and od is not None and od < today:
                warn(where + ": العرض منتهٍ (" + od.isoformat() + ") — لن يُنشر")
                p["offer"] = ""
            places.append(p)
    places.sort(key=lambda x: (not x["sponsored"], norm_ar(x["name_ar"])))
    return places


def vstatus(p):
    """(صنف css، نص الحالة) — لا يُدَّعى تحقق بشري غير مسجل."""
    d = "<bdi dir=\"ltr\">%s</bdi>" % p["vdate"].isoformat() if p["vdate"] else ""
    if p["vtype"] == "human":
        if p["stale"]:
            return "stale", "آخر تحقق بشري: %s — قد تكون المعلومات قديمة" % d
        return "ok", "تحقق بشري: %s" % d
    if p["vtype"] == "auto":
        return "auto", "مراجعة آلية: %s — لم تُؤكَّد بالاتصال" % d
    return "none", "لم يُتحقق منه بعد"


def groups(places, cfg):
    cats = {}
    for c in cfg["categories"]:
        cats[c["slug"]] = dict(c, items=[])
    for p in places:
        cats[p["cat"]["slug"]]["items"].append(p)
    return [c for c in cats.values() if c["items"]]


# ------------------------------------------------------------------ الهيكل

def base_path(cfg):
    from urllib.parse import urlparse
    return urlparse(cfg["base_url"]).path.rstrip("/")


def nav_items(cfg):
    return [("/", "الرئيسية"), ("/search/", "الأنشطة"), ("/offers/", "العروض"),
            ("/garde/", 'حراسة <span class="lbl-long">الصيدليات</span>'), ("/about/", "عن الدليل")]


def page(cfg, title, desc, path, body, ld=None, noindex=False, body_class=""):
    bp = base_path(cfg)
    url = cfg["base_url"].rstrip("/") + path
    head_ld = ""
    if ld:
        head_ld = '<script type="application/ld+json">%s</script>\n' % json.dumps(ld, ensure_ascii=False)
    robots = '<meta name="robots" content="noindex">\n' if noindex else ""
    nav = "".join('<a class="nav-%s" href="%s%s/">%s</a>'
                  % (href.strip("/").replace("/", "-") or "home", bp,
                     "" if href == "/" else href.rstrip("/"), label)
                  for href, label in nav_items(cfg))
    email = cfg.get("contact_email", "").strip()
    mail_link = ('<a href="mailto:%s">%s</a>' % (esc(email), esc(email))) if email else "<span>—</span>"
    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="{esc(cfg['theme_color'])}">
{robots}<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(cfg['site_name'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:locale" content="ar_MA">
<link rel="icon" href="{FAVICON}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Noto+Kufi+Arabic:wght@500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{bp}/assets/styles.css">
{head_ld}</head>
<body class="{esc(body_class)}" data-counter="{esc(cfg.get("counter_endpoint", ""))}" data-counter-key="{esc(cfg.get("counter_key", ""))}">
<a class="skip" href="#main">تجاوز إلى المحتوى</a>
<header class="site-head">
  <div class="wrap head-in">
    <a class="brand" href="{bp}/" aria-label="{esc(cfg['site_name'])} — الصفحة الرئيسية">
      {BRAND_MARK}
      <span class="brand-txt"><b>دليل <span>تطوان</span></b><small>أنشطة وخدمات المدينة</small></span>
    </a>
    <nav class="nav" aria-label="التنقل الرئيسي">
      {nav}
      <a class="nav-cta" href="{bp}/submit/">أضف نشاطك</a>
    </nav>
  </div>
</header>
<main id="main" tabindex="-1">
{body}
</main>
<footer class="site-foot">
  <div class="wrap foot-in">
    <div>
      <b>{esc(cfg['site_name'])}</b>
      <p>{esc(cfg['tagline'])}. كل معلومة منشورة مرتبطة بمصدرها وتاريخ التحقق منها، والخانة غير المتوفرة تُترك فارغة بدل التخمين.</p>
    </div>
    <div>
      <b>روابط</b>
      <a href="{bp}/search/">كل الأنشطة</a>
      <a href="{bp}/offers/">العروض والتخفيضات</a>
      <a href="{bp}/garde/">صيدليات الحراسة</a>
      <a href="{bp}/submit/">إضافة نشاط أو تصحيح بيانات</a>
      <a href="{bp}/numbers/">أرقام النشاط</a>
    </div>
    <div>
      <b>البيانات والتواصل</b>
      <a href="{bp}/about/">عن الدليل وشارات التحقق</a>
      <a href="{bp}/policy/">سياسة البيانات (09-08)</a>
      {mail_link}
      <p class="small">صنع في تطوان</p>
    </div>
  </div>
</footer>
<script src="{bp}/assets/app.js" defer></script>
</body>
</html>
"""


# ------------------------------------------------------------------ المكوّنات

def badge(p):
    if p["sponsored"]:
        return '<span class="vbadge is-spons">%s مُموَّل</span>' % icon("star")
    cls, _ = vstatus(p)
    if cls == "auto":
        return '<span class="vbadge is-auto">%s مراجعة آلية</span>' % icon("shield")
    if cls == "stale":
        return '<span class="vbadge is-stale">%s تحقق قديم</span>' % icon("clock")
    if cls == "ok":
        return '<span class="vbadge is-ok">%s محقق</span>' % icon("check")
    return ""


def biz_card(cfg, p):
    bp = base_path(cfg)
    c = p["cat"]
    chips = ['<a class="chip chip-cat" href="%s/c/%s/">%s%s</a>' % (bp, c["slug"], icon(c["icon"]), esc(c["name"]))]
    if p["neighborhood"]:
        chips.append('<span class="chip chip-area">%s%s</span>' % (icon("pin"), esc(p["neighborhood"])))
    if p["sponsored"]:
        chips.append('<span class="chip chip-spons">%sمُموَّل</span>' % icon("star"))
    msg = "السلام عليكم، وصلت إلى %s عبر دليل تطوان" % p["name_ar"]
    acts = []
    if p["tel"]:
        acts.append('<a class="btn btn-ghost btn-sm" data-biz="%s" data-evt="call" href="%s" aria-label="اتصل بـ %s">%s</a>'
                    % (p["id"], esc(tel_href(p["phones"][0])), esc(p["name_ar"]), icon("phone")))
        acts.append('<a class="btn btn-wa btn-sm" data-biz="%s" data-evt="wa" href="%s" target="_blank" rel="noopener" aria-label="واتساب %s">%s</a>'
                    % (p["id"], esc(wa_href(p["phones"][0], msg)), esc(p["name_ar"]), icon("wa")))
    return ('<article class="biz">'
            '<div class="chips">%s</div>'
            '<h3><a href="%s/p/%s/">%s</a></h3>'
            '%s'
            '<div class="biz-foot"><span class="addr">%s%s</span><span class="actions">%s</span></div>'
            '</article>') % (
        "".join(chips), bp, p["id"], esc(p["name_ar"]),
        ('<p class="desc">%s</p>' % esc(p["desc"])) if p["desc"] else "",
        icon("pin"), esc(p["address"] or "تطوان"),
        "".join(acts))


def cat_card(cfg, c):
    bp = base_path(cfg)
    return ('<a class="cat" href="%s/c/%s/"><span class="ico">%s</span>'
            '<span><b>%s</b><small>%d نشاطا</small></span></a>'
            % (bp, c["slug"], icon(c["icon"]), esc(c["name"]), len(c["items"])))


HERO_ART = """<svg class="hero-art" viewBox="0 0 560 340" preserveAspectRatio="xMinYMax meet" aria-hidden="true">
<defs><linearGradient id="hg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".16"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient></defs>
<path d="M0 340V214c46-6 62-40 96-40s44 26 74 26 44-34 78-34 46 30 80 30 52-24 84-24 42 30 74 36 54 6 74 4v128z" fill="url(#hg)"/>
<g stroke="#ffffff" stroke-opacity=".22" fill="none" stroke-width="1.4">
<path d="M104 340v-52c0-13 10-23 23-23s23 10 23 23v52"/><path d="M168 340v-52c0-13 10-23 23-23s23 10 23 23v52"/>
<path d="M232 340v-64c0-13 10-23 23-23s23 10 23 23v64"/>
<path d="M296 340v-52c0-13 10-23 23-23s23 10 23 23v52"/><path d="M360 340v-52c0-13 10-23 23-23s23 10 23 23v52"/>
<path d="M96 340h300"/><path d="M104 264h23M168 264h23M232 253h23M296 264h23M360 264h23"/></g>
<g fill="#ffffff" fill-opacity=".1">
<rect x="424" y="188" width="34" height="152" rx="4"/><rect x="418" y="176" width="46" height="14" rx="4"/>
<circle cx="441" cy="170" r="9"/><rect x="439" y="148" width="4" height="16" rx="2"/></g>
<g stroke="#c99a3f" stroke-opacity=".5" fill="none" stroke-width="1.4"><path d="M424 214h34M424 250h34M424 286h34"/></g>
</svg>"""


def hero(cfg, h1, lead, extra="", eyebrow="بيانات موثقة من مصادر معلنة", small=False):
    cls = "hero hero-sm" if small else "hero"
    return f"""<section class="{cls}">
{HERO_ART}
<div class="wrap hero-in">
  <span class="eyebrow">{icon("check")}{esc(eyebrow)}</span>
  <h1>{h1}</h1>
  <p class="lead">{lead}</p>
  {extra}
</div></section>"""


def home_body(cfg, places, cats, today):
    bp = base_path(cfg)
    recent = sorted(places, key=lambda p: (p["vdate"] or dt.date(2000, 1, 1)), reverse=True)[:6]
    quick = "".join('<a href="%s/c/%s/">%s</a>' % (bp, c["slug"], esc(c["name"])) for c in cats[:8])
    stats = ('<ul class="hero-stats"><li><b>%d</b><span>نشاطا وخدمة</span></li>'
             '<li><b>%d</b><span>تصنيفا</span></li><li><b>%d</b><span>منطقة مسجلة</span></li></ul>'
             % (len(places), len(cats), len({p["neighborhood"] for p in places if p["neighborhood"]})))
    search = ('<form class="searchbar" action="%s/search/" method="get" role="search">'
              '<label class="sr-only" for="q">بحث</label>'
              '<input id="q" name="q" type="search" placeholder="ابحث بالاسم أو الخدمة…">'
              '<button class="btn btn-search" type="submit">%s<span>بحث</span></button></form>' % (bp, icon("search")))
    return (hero(cfg, "كل أنشطة تطوان <em>وخدماتها</em>", esc(cfg["home_intro"]), search + stats + '<div class="quick">%s</div>' % quick)
            + f"""
<div class="wrap">
  <section class="section">
    <div class="section-head"><div><h2>تصفح حسب التصنيف</h2><p>من المقهى إلى العيادة، كل ما تحتاجه في المدينة.</p></div>
    <a class="btn btn-ghost btn-sm" href="{bp}/search/">كل الأنشطة {icon("arrow")}</a></div>
    <div class="cats">{"".join(cat_card(cfg, c) for c in cats)}</div>
  </section>
  <section class="section">
    <div class="section-head"><div><h2>أحدث ما راجعناه</h2><p>كل نشاط مرتبط بمصدره وتاريخ مراجعته. الشارة تقول هل تحققنا بالاتصال أم لا.</p></div></div>
    <div class="grid">{"".join(biz_card(cfg, p) for p in recent)}</div>
  </section>
  <section class="section">
    <div class="panel cta-panel">
      <div><h2>عندك نشاط في تطوان؟</h2><p class="muted">أضفه مجانا. راجع بياناته بنفسك، وأرسل عروضك ليظهر في قسم العروض.</p></div>
      <a class="btn btn-clay" href="{bp}/submit/">أضف نشاطك الآن {icon("arrow")}</a>
    </div>
  </section>
</div>""")


def category_body(cfg, c, cats, places_all):
    bp = base_path(cfg)
    others = [x for x in cats if x["slug"] != c["slug"]]
    return (hero(cfg, esc(c["name"]) + " في تطوان",
                 "%d نشاطا مصنّفا تحت «%s». كل بطاقة تحمل حيّها وتاريخ مراجعة بياناتها."
                 % (len(c["items"]), esc(c["name"])), small=True)
            + f"""<div class="wrap"><section class="section">
<div class="result-bar"><span>{len(c["items"])} نتيجة</span><a href="{bp}/search/">البحث في كل الأنشطة</a></div>
<div class="grid">{"".join(biz_card(cfg, p) for p in c["items"])}</div>
</section>
<section class="section"><div class="section-head"><div><h2>تصنيفات أخرى</h2></div></div>
<div class="cats">{"".join(cat_card(cfg, x) for x in others)}</div></section></div>""")


def hours_table(p):
    h = p["hours_json"]
    if not h:
        if p["hours"]:
            return '<p class="small muted">كما ورد في المصدر: %s</p>' % esc(p["hours"])
        return '<p class="muted">لم تُسجل مواعيد العمل. يفضل الاتصال قبل الزيارة.</p>'
    rows = []
    for key, label in DAYS:
        v = h.get(key)
        rs = []
        if isinstance(v, list):
            for it in v:
                if isinstance(it, list) and len(it) >= 2:
                    rs.append("%s – %s" % (it[0], it[1]))
                elif isinstance(it, str):
                    rs.append(it)
        rows.append('<tr><th scope="row">%s</th><td class="num">%s</td></tr>'
                    % (label, ltr(" · ".join(rs)) if rs else '<span class="muted">مغلق</span>'))
    return '<table class="hours"><caption class="sr-only">مواعيد العمل الأسبوعية</caption>%s</table>' % "".join(rows)


def business_body(cfg, p, places_all):
    bp = base_path(cfg)
    c = p["cat"]
    cls, txt = vstatus(p)
    msg = "السلام عليكم، وصلت إلى %s عبر دليل تطوان" % p["name_ar"]
    related = [x for x in places_all if x["cat"]["slug"] == c["slug"] and x["id"] != p["id"]][:3]
    kv = ['<dt>التصنيف</dt><dd><a href="%s/c/%s/">%s</a>%s</dd>'
          % (bp, c["slug"], esc(c["name"]), (" — " + esc(p["sub"])) if p["sub"] else "")]
    if p["neighborhood"]:
        kv.append('<dt>المنطقة</dt><dd>%s</dd>' % esc(p["neighborhood"]))
    kv.append('<dt>العنوان</dt><dd>%s</dd>' % esc(p["address"] or "غير مسجل"))
    if p["tel"]:
        kv.append('<dt>الهاتف</dt><dd><a href="%s">%s</a></dd>' % (esc(tel_href(p["phones"][0])), ltr(intl_phone(p["phones"][0]), 1)))
        for extra in p["phones"][1:]:
            kv.append('<dt></dt><dd><a href="%s">%s</a></dd>' % (esc(tel_href(extra)), ltr(intl_phone(extra), 1)))
    if p["website"]:
        kv.append('<dt>الموقع</dt><dd><a href="%s" target="_blank" rel="noopener nofollow">%s</a></dd>'
                  % (esc(p["website"]), ltr(re.sub(r"^https?://", "", p["website"]))))
    src = ""
    if p["source"]:
        src = ('<a href="%s" target="_blank" rel="noopener nofollow">%s</a>'
               % (esc(p["source"]), ltr(re.sub(r"^https?://", "", p["source"]))))
    else:
        src = "غير مسجل"
    vdate = ltr(p["vdate"].isoformat(), 1) if p["vdate"] else "غير مسجل"
    side_btns = []
    if p["tel"]:
        side_btns.append('<a class="btn btn-wa" data-biz="%s" data-evt="wa" href="%s" target="_blank" rel="noopener">%s واتساب</a>'
                         % (p["id"], esc(wa_href(p["phones"][0], msg)), icon("wa")))
        side_btns.append('<a class="btn btn-ghost" data-biz="%s" data-evt="call" href="%s">%s اتصال</a>'
                         % (p["id"], esc(tel_href(p["phones"][0])), icon("phone")))
    else:
        side_btns.append('<p class="small muted">لا يوجد رقم معلن لهذا النشاط.</p>')
    if p["website"]:
        side_btns.append('<a class="btn btn-ghost" href="%s" target="_blank" rel="noopener nofollow">%s الموقع الرسمي</a>'
                         % (esc(p["website"]), icon("globe")))
    side_btns.append('<a class="btn btn-ghost btn-sm" href="%s/submit/?fix=%s">أبلغ عن تصحيح في البيانات</a>'
                     % (bp, esc(p["id"])))
    maps = ('https://www.google.com/maps/search/?api=1&query=' +
            quote_plus((p["name_ar"] + " " + (p["address"] or "") + " تطوان").strip()))
    return f"""<div class="wrap"><div class="biz-page"><div>
<div class="biz-head">
  <div class="chips"><a class="chip" href="{bp}/c/{c['slug']}/">{esc(c['name'])}</a>
  {('<span class="chip">%s</span>' % esc(p['sub'])) if p['sub'] else ''}
  {('<span class="chip">%s</span>' % esc(p['neighborhood'])) if p['neighborhood'] else ''}
  </div>
  <h1>{esc(p['name_ar'])}</h1>
  <p class="addr-line">{esc(p['address'] or 'تطوان، المغرب')}</p>
</div>
<div class="panel">
  <div class="vrow">{badge(p)}<span class="vstat {cls}">{txt}</span></div>
  <h2>عن النشاط</h2>
  <p>{esc(p['desc'] or 'لم يُسجل وصف لهذا النشاط بعد. البيانات المعروضة هي ما وجدناه في المصدر المذكور أسفل الصفحة.')}</p>
  <dl class="kv">{''.join(kv)}</dl>
</div>
<div class="panel"><h2>مواعيد العمل</h2>{hours_table(p)}</div>
<div class="panel"><h2>الموقع والمصدر</h2>
  <p>{esc(p['address'] or p['neighborhood'] or 'تطوان')}</p>
  <a class="btn btn-ghost btn-sm" data-biz="{p['id']}" data-evt="map" href="{esc(maps)}" target="_blank" rel="noopener">{icon('pin')} افتح في خرائط جوجل</a>
  <p class="small muted src-line">المصدر: {src} · تاريخ المراجعة: {vdate}</p>
</div>
{('<div class="section"><div class="section-head"><div><h2>أنشطة مشابهة</h2></div></div><div class="grid">%s</div></div>' % "".join(biz_card(cfg, x) for x in related)) if related else ''}
</div>
<aside class="side">
  <div class="panel contact-card"><h3>تواصل مباشرة</h3>{''.join(side_btns)}</div>
  <div class="panel"><h3>سياسة البيانات</h3>
    <p class="small muted">كل معلومة هنا مأخوذة من مصدر معلن للنشاط ومؤرخة. الخانة غير المتوفرة تُترك فارغة بدل التخمين. يمكن لصاحب النشاط طلب تصحيح أو حذف بياناته في أي وقت.</p>
    <a class="small" href="{bp}/policy/">تفاصيل سياسة البيانات</a>
  </div>
</aside></div></div>"""


def search_body(cfg, places, cats):
    bp = base_path(cfg)
    cat_opts = "".join('<option value="%s">%s (%d)</option>' % (c["slug"], esc(c["name"]), len(c["items"])) for c in cats)
    area_opts = "".join('<option value="%s">%s</option>' % (esc(a), esc(a))
                        for a in sorted({p["neighborhood"] for p in places if p["neighborhood"]}))
    return (hero(cfg, "الأنشطة والخدمات", "ابحث بالاسم أو الخدمة، أو صفِّ بالتصنيف والمنطقة.", small=True)
            + f"""<div class="wrap"><section class="section">
<form class="filters" id="filters" role="search" aria-label="تصفية النتائج">
  <div class="field full"><label for="f-q">بحث</label><input id="f-q" name="q" type="search" placeholder="اسم النشاط أو الخدمة…" autocomplete="off"></div>
  <div class="field"><label for="f-cat">التصنيف</label><select id="f-cat" name="cat"><option value="">كل التصنيفات</option>{cat_opts}</select></div>
  <div class="field"><label for="f-area">المنطقة</label><select id="f-area" name="area"><option value="">كل المناطق</option>{area_opts}</select></div>
  <div class="field"><label for="f-sort">الترتيب</label><select id="f-sort" name="sort">
    <option value="name">أبجديا</option><option value="recent">الأحدث مراجعة</option><option value="area">حسب المنطقة</option></select></div>
  <div class="field"><label for="f-reset">&nbsp;</label><button class="btn btn-ghost" type="reset" id="f-reset">إفراغ</button></div>
</form>
<div class="result-bar"><span id="count">…</span><span class="muted">اضغط على نشاط لعرض صفحته الكاملة</span></div>
<div class="grid" id="results" data-src="{bp}/data/index.json"></div>
<p class="empty" id="empty" hidden>لا نتيجة بهذه المعايير. جرّب كلمة أعم أو أزل التصفية.</p>
<noscript><p class="alert">البحث يحتاج تفعيل الجافاسكريبت. يمكنك تصفح التصنيفات من الصفحة الرئيسية.</p></noscript>
</section></div>""")


def offers_body(cfg, places):
    bp = base_path(cfg)
    items = [p for p in places if p["offer"]]
    if not items:
        cards = ('<div class="empty"><h2>لا توجد عروض منشورة حاليا</h2>'
                 '<p>قسم العروض مخصص للأنشطة التي ترسل عرضا مكتوبا وواضحا. لا نكتب عروضا نيابة عن أحد، '
                 'ولا ننشر عرضا بلا تاريخ انتهاء.</p>'
                 '<a class="btn btn-clay" href="%s/submit/">أرسل عرضك %s</a></div>' % (bp, icon("arrow")))
    else:
        cards = '<div class="offers-grid">%s</div>' % "".join(
            '<article class="offer-card%s"><span class="offer-ribbon">%s</span><div class="offer-body">'
            '<h3><a href="%s/p/%s/">%s</a></h3><p>%s</p><ul class="offer-meta">%s</ul>'
            '<a class="btn btn-ghost btn-sm" href="%s/p/%s/">صفحة النشاط</a></div></article>'
            % (" offer-sample" if False else "", "عرض",
               bp, p["id"], esc(p["name_ar"]), esc(p["offer"]),
               ("<li>%s ساري حتى %s</li>" % (icon("clock"), ltr(p["offer_until"].isoformat()))) if p["offer_until"] else "",
               bp, p["id"])
            for p in items)
    return (hero(cfg, "العروض والتخفيضات", "عروض مكتوبة من الأنشطة نفسها، مع تاريخ انتهاء. كل عرض هنا مُموَّل ووسم بذلك.",
                 small=True)
            + '<div class="wrap"><section class="section">%s</section></div>' % cards)


def about_body(cfg, places):
    bp = base_path(cfg)
    auto = sum(1 for p in places if p["vtype"] == "auto")
    human = sum(1 for p in places if p["vtype"] == "human")
    return (hero(cfg, "عن الدليل", "دليل مستقل لأنشطة تطوان وخدماتها. الهدف أن تجد المعلومة العملية وتعرف من أين جاءت ومتى.", small=True)
            + f"""<div class="wrap"><section class="section"><article class="panel prose">
<h2>ماذا تعني الشارات؟</h2>
<ul>
<li><strong>محقق (تحقق بشري)</strong>: تواصلنا مع النشاط بالاتصال أو الزيارة في التاريخ المذكور، والمصدر مكتوب في صفحته.</li>
<li><strong>تحقق قديم</strong>: مرّ أكثر من {cfg['stale_after_days']} يوما على آخر تحقق بشري، فقد تكون المعلومات قد تغيرت.</li>
<li><strong>مراجعة آلية</strong>: قرأنا صفحة النشاط المعلنة على الإنترنت فقط، ولم نؤكدها بالاتصال. هذا حال {auto} نشاطا اليوم.</li>
<li><strong>لم يُتحقق منه بعد</strong>: المعلومة منشورة كما وصلتنا دون تحقق.</li>
<li><strong>مُموَّل</strong>: ظهور مدفوع. الدفع لا يغيّر شارة التحقق ولا البيانات المنشورة، ويُوسم دائما.</li>
</ul>
<h2>ما لا نفعله</h2>
<ul>
<li>لا نخترع معلومات. الخانة التي لا نعرفها تُترك فارغة أو تُحذف، بدل تخمينها.</li>
<li>لا ننشر تقييمات أو نجوما لم يكتبها زبون حقيقي.</li>
<li>لا ننشر أرقام هواتف خاصة، فقط أرقام معلنة للنشاط نفسه.</li>
</ul>
<h2>حالة البيانات اليوم</h2>
<p>{len(places)} نشاطا منشورا، منها {human} بتحقق بشري و{auto} بمراجعة آلية. تاريخ آخر مراجعة جماعية: 2026-12-10.</p>
<h2>تصحيح أو حذف</h2>
<p>إن وجدت معلومة خاطئة، أو كنت صاحب نشاط وتريد تعديل بياناتك أو حذفها، راسلنا على
<a href="mailto:{esc(cfg.get('contact_email',''))}">{esc(cfg.get('contact_email',''))}</a>
أو من <a href="{bp}/submit/?fix=1">صفحة التصحيح</a>. نحذف أو نصحيح خلال مدة معقولة من التحقق من الطلب.</p>
</article></section></div>""")


def policy_body(cfg, places):
    email = esc(cfg.get("contact_email", ""))
    return (hero(cfg, "سياسة البيانات", "ما ننشره، ومن أين جاء، وكيف تطلب تصحيحه أو حذفه. وفق القانون المغربي 09-08 المتعلق بحماية الأشخاص الذاتيين تجاه معالجة المعطيات ذات الطابع الشخصي.", small=True)
            + f"""<div class="wrap"><section class="section"><article class="panel prose">
<h2>1. ما ننشره</h2>
<p>لكل نشاط منشور: الاسم التجاري، التصنيف، العنوان المهني، رقم الهاتف المهني المعلن، الموقع الإلكتروني إن وُجد، وصف مختصر، ومواعيد العمل إن كانت معلنة. لا ننشر أي معطى شخصي لصاحب النشاط (رقم شخصي، بريد شخصي، صورة، معطيات مالية أو صحية).</p>
<h2>2. من أين تأتي المعلومة</h2>
<p>من صفحات الأنشطة المعلنة على الإنترنت (موقع النشاط أو صفحاته العمومية)، وتاريخ المراجعة مكتوب في كل صفحة نشاط. {len(places)} نشاطا منشورا حاليا، كلها بمراجعة آلية وليست مؤكدة بالاتصال.</p>
<h2>3. الأساس والغرض</h2>
<p>المعالجة تخص معطيات مهنية معلنة لغرض إخباري ودليلي: تمكين العموم من الوصول إلى نشاط تجاري أو خدمي. لا تُستعمل المعطيات لأي غرض آخر، ولا تُباع ولا تُشارك مع أطراف ثالثة.</p>
<h2>4. مدة الحفظ</h2>
<p>تبقى بيانات النشاط منشورة ما دام النشاط قائما. عند طلب الحذف تُحذف الصفحة ومحتواها، ويُحتفظ بأثر الطلب فقط.</p>
<h2>5. حقوقك</h2>
<p>لكل صاحب نشاط الحق في الاطلاع على بياناته المنشورة وتصحيحها أو حذفها. الطلب يُرسل إلى <a href="mailto:{email}">{email}</a> مع ما يثبت صفة الطالب (مثال: بريد مهني على نطاق النشاط، أو مكالمة تحقق). نستجيب في أقرب أجل ممكن، وفي حدود 15 يوما كأقصى تقدير.</p>
<h2>6. الشارات والتحقق</h2>
<p>الشارة تصف مصدر المعلومة لا أكثر: «مراجعة آلية» تعني أننا قرأنا مصدرا معلنا، و«محقق» تعني أننا اتصلنا أو زرنا. الدفع مقابل الظهور لا يمنح شارة تحقق.</p>
<h2>7. الكوكيز والتتبع</h2>
<p>لا نستعمل كوكيز تتبع ولا إعلانات. الموقع ثابت لا يجمع بيانات زوار. أرقام الاتصال والواتساب تُفتح مباشرة في تطبيق الزائر.</p>
<h2>8. الجهة المسؤولة</h2>
<p>دليل تطوان، تطوان، المغرب. للتواصل: <a href="mailto:{email}">{email}</a>. ويمكن اللجوء إلى اللجنة الوطنية لمراقبة حماية المعطيات ذات الطابع الشخصي (CNDP) عند الاقتضاء.</p>
</article></section></div>""")


def fmt_ts(v):
    v = str(v or "")
    if "T" in v:
        v = v.split("+")[0].split("Z")[0].replace("T", " ")[:16]
    return v


def garde_body(cfg, garde, today):
    bp = base_path(cfg)
    phone = cfg.get("garde_phone", "")
    phone_disp = cfg.get("garde_phone_display", "") or phone
    tel = ('<a class="btn btn-clay" href="%s">%s %s</a>' % (esc(tel_href(phone)), icon("phone"), ltr(phone_disp, 1))) if phone else ""
    last = garde.get("date") or ""
    verified_today = (garde.get("status") == "verified" and last == today.isoformat()
                      and bool(garde.get("pharmacies")))
    if verified_today:
        rows = "".join(
            '<article class="biz"><h3>%s</h3><p class="desc">%s</p><div class="biz-foot">'
            '<span class="addr">%s%s</span><span class="actions">%s</span></div></article>'
            % (esc(x.get("name", "")), esc(x.get("note", "")), icon("pin"), esc(x.get("address", "")),
               ('<a class="btn btn-wa btn-sm" href="%s">%s</a>' % (esc(tel_href(x.get("phone", ""))), icon("phone")))
               if x.get("phone") else "")
            for x in garde.get("pharmacies", []))
        state = ('<div class="notice">تم التحقق من لائحة اليوم من مصدرين مستقلين: %s</div><div class="grid">%s</div>'
                 % (esc("، ".join(garde.get("sources", []))), rows))
    else:
        state = ('<div class="panel gstate"><h2>لم نتمكن من التحقق من لائحة اليوم</h2>'
                 '<p>لا نعرض لائحة حراسة لم نتحقق منها. نشر صيدلية خاطئة في الليل قد يوجّه شخصا إلى باب مغلق، '
                 'ولذلك نفضّل أن نقول «لا نعرف» بدل أن نعرض لائحة الأمس على أنها لائحة اليوم.</p>'
                 '<p class="small muted">آخر تاريخ تحقق: %s%s</p>%s</div>'
                 % (ltr(last) if last else "لا يوجد",
                    (" · آخر فحص: " + ltr(fmt_ts(garde.get("checked_at", "")))) if garde.get("checked_at") else "",
                    ('<p class="small">المصدر الوحيد الذي يضبط الحراسة محليا هو نقابة صيادلة تطوان، ولا تسمح مصادرنا الإلكترونية '
                     'بإعادة نشر لوائحها. لذلك نعطي رقم النقابة مباشرة.</p>') ))
    return (hero(cfg, "صيدليات الحراسة اليوم", "لائحة حراسة تطوان تُضبط يوميا من طرف نقابة الصيادلة. ننشرها فقط بعد التحقق، ونقول بوضوح حين لا نتحقق.",
                 small=True)
            + f"""<div class="wrap"><section class="section">
<div class="panel ginfo">
  <h2>حالة اللائحة اليوم</h2>
  <p class="small muted">تاريخ الصفحة: {ltr(today.isoformat())} · تُحدَّث تلقائيا كل يوم، ولا تُعرض لائحة إلا إذا كان تاريخها هو تاريخ اليوم.</p>
  {state}
  <div class="gcall">{tel}</div>
</div>
<div class="panel prose">
  <h2>لماذا قد لا تجد اللائحة هنا؟</h2>
  <p>في تطوان تُنظَّم الحراسة من طرف نقابة صيادلة المدينة، وتُنشر اللوائح في الغالب على شكل صورة أو إعلان محلي، لا في ملف آلي. 
  والمواقع التي تعيد نشرها تشترط عدم إعادة الاستعمال، أو تعرض تاريخا قديما تحت عنوان «اليوم». لا نستعمل أي مصدر لا يسمح بذلك، 
  ولا نعرض لائحة من يوم سابق على أنها لائحة اليوم.</p>
  <h2>ماذا تفعل الآن؟</h2>
  <ul>
  <li>اتصل بنقابة صيادلة تطوان على الرقم أعلاه واسأل عن صيدلية الحراسة الليلة.</li>
  <li>في حالة استعجاب صحي اتصل بـ 141 (المساعدة الطبية المستعجلة) أو 15 (الوقاية المدنية).</li>
  <li>إن كنت صيدلية وتريد أن ننشر لائحتك، راسلنا من <a href="{bp}/submit/">صفحة التواصل</a>.</li>
  </ul>
</div>
</section></div>""")


def owner_token(cfg, pid):
    secret = cfg.get("numbers_secret", "")
    if not secret:
        return ""
    return hmac.new(secret.encode("utf-8"), pid.encode("utf-8"), hashlib.sha256).hexdigest()[:20]


def numbers_body(cfg, stats, places):
    live = bool(cfg.get("counter_endpoint"))
    state = ("العدّاد مفعّل ويجمع النقرات." if live else
             "العدّاد مبني ولم يُفعّل بعد: لا تُرسل أي نقرة ولا يُحمّل أي سكربت من طرف ثالث.")
    return (hero(cfg, "أرقام النشاط", "ماذا جلب لك دليلك: نقرات الاتصال والواتساب والخريطة، بلا أسماء ولا تتبع.", small=True)
            + f"""<div class="wrap"><section class="section"><article class="panel prose">
<h2>ما الذي نعدّه</h2>
<p>ثلاثة أزرار فقط: «اتصال»، «واتساب»، «افتح في خرائط جوجل». كل نقرة تُسجل كعدّاد واحد للنشاط في ذلك اليوم.</p>
<h2>ما لا نجمعه</h2>
<ul>
<li>لا كوكيز، ولا معرّف زائر، ولا بصمة متصفح.</li>
<li>لا نخزّن عنوان IP ولا نستنتج منه الموقع. الخادم لا يحفظه.</li>
<li>لا نعرف من أنت حين تنقر، ولا نستطيع إعادة بناء زيارة فرد.</li>
<li>لا سكربت تحليلات خارجي في الصفحة: العدّاد عندنا.</li>
</ul>
<h2>الحالة الآن</h2>
<p>{state}</p>
<h2>ماذا يرى صاحب النشاط</h2>
<p>صفحة أرقام خاصة بنشاطه، على رابط لا يُخمَّن، تُظهر مجموع النقرات لكل زر. لا يظهر فيها أي شيء عن الزوار، ولا تُفهرس في محركات البحث.</p>
<h2>قبل أن تدفع</h2>
<p>لا يوجد في هذا الموقع أي سعر ولا أي طلب دفع. الأرقام هنا مجانية وتُعطى لكل نشاط منشور. أي اتفاق على ظهور مدفوع يتم مع صاحب الدليل مباشرة، خارج الموقع.</p>
<h2>طلب أرقامك</h2>
<p>راسل <a href="mailto:{esc(cfg.get('contact_email',''))}">{esc(cfg.get('contact_email',''))}</a> من بريد النشاط أو اذكر رقمه المعلن، ونرسل لك رابط صفحة أرقامك.</p>
</article></section></div>""")


def owner_numbers_body(cfg, p, st):
    bp = base_path(cfg)
    rows = [("اتصال", st.get("call", 0)), ("واتساب", st.get("wa", 0)), ("خريطة", st.get("map", 0))]
    total = sum(v for _, v in rows)
    cells = "".join('<tr><th scope="row">%s</th><td class="num">%s</td></tr>' % (esc(k), v) for k, v in rows)
    return (hero(cfg, "أرقام " + esc(p["name_ar"]), "هذه الصفحة خاصة بهذا النشاط. لا تُفهرس ولا تظهر في البحث.", small=True)
            + f"""<div class="wrap"><section class="section">
<div class="panel"><h2>المجموع: {total} نقرة</h2>
<table class="hours"><tbody>{cells}</tbody></table>
<p class="small muted">نقرات مجمّعة بلا أي معطى شخصي. قد تتضمن نقراتك أنت أثناء التجربة.</p></div>
<div class="panel" style="margin-top:12px"><h2>ما تعنيه هذه الأرقام</h2>
<p>نقرة اتصال أو واتساب تعني أن شخصا أراد التواصل معك من هذه الصفحة. لا تعني أنه اتصل فعلا ولا أنه زبون.</p>
<p><a class="btn btn-ghost btn-sm" href="{bp}/p/{p['id']}/">صفحة النشاط</a>
<a class="btn btn-ghost btn-sm" href="{bp}/numbers/">كيف نعدّ</a></p></div>
</section></div>""")


def submit_body(cfg):
    bp = base_path(cfg)
    cats = "".join('<option value="%s">%s</option>' % (esc(c["name"]), esc(c["name"])) for c in cfg["categories"])
    email = cfg.get("contact_email", "")
    return (hero(cfg, "أضف نشاطك أو صحّح بياناتك", "املأ ما تعرفه، وسنراجع الطلب قبل النشر. لا ننشر معلومة لم يرسلها صاحب النشاط أو لم نتحقق منها.",
                 small=True)
            + f"""<div class="wrap"><section class="section"><div class="panel">
<form class="form" id="submit-form" data-email="{esc(email)}" data-wa="{esc(cfg.get('contact_whatsapp',''))}">
  <div class="row">
    <div class="field"><label for="s-name">اسم النشاط *</label><input id="s-name" name="name" required></div>
    <div class="field"><label for="s-cat">التصنيف</label><select id="s-cat" name="cat"><option value="">اختر…</option>{cats}</select></div>
  </div>
  <div class="row">
    <div class="field"><label for="s-area">المنطقة / الحي</label><input id="s-area" name="area"></div>
    <div class="field"><label for="s-addr">العنوان</label><input id="s-addr" name="address"></div>
  </div>
  <div class="row">
    <div class="field"><label for="s-phone">هاتف النشاط</label><input id="s-phone" name="phone" inputmode="tel" placeholder="05xxxxxxxx"></div>
    <div class="field"><label for="s-hours">مواعيد العمل</label><input id="s-hours" name="hours" placeholder="09:00–19:00"></div>
  </div>
  <div class="field full"><label for="s-msg">ما تريد إضافته أو تصحيحه *</label><textarea id="s-msg" name="message" rows="4" required></textarea></div>
  <div class="field full"><label for="s-contact">كيف نتواصل معك؟ (بريد أو هاتف)</label><input id="s-contact" name="contact"></div>
  <button class="btn btn-clay" type="submit">{icon("arrow")} إرسال الطلب</button>
  <p class="form-note">الزر يفتح بريدك الإلكتروني برسالة جاهزة إلى {esc(email)}. لا يوجد حساب ولا قاعدة بيانات لهذا النموذج بعد، ولذلك لا نخزّن ما تكتبه هنا.</p>
</form>
<p class="notice" id="submit-ok" hidden>فتحنا لك رسالة بريد جاهزة. إن لم تُفتح، راسلنا مباشرة على {esc(email)}.</p>
</div></section></div>""")


def notfound_body(cfg):
    bp = base_path(cfg)
    return ('<div class="wrap"><section class="section"><div class="empty">'
            '<h1>الصفحة غير موجودة</h1><p>قد يكون الرابط قديما أو مكتوبا خطأ.</p>'
            '<a class="btn" href="%s/">العودة إلى الرئيسية</a> '
            '<a class="btn btn-ghost" href="%s/search/">تصفح الأنشطة</a>'
            '</div></section></div>' % (bp, bp))


def sitemap(cfg, cats, places, today):
    base = cfg["base_url"].rstrip("/")
    urls = [(base + "/", today), (base + "/search/", today), (base + "/offers/", today),
            (base + "/about/", today), (base + "/policy/", today), (base + "/garde/", today),
            (base + "/submit/", today)]
    urls += [(base + "/c/" + c["slug"] + "/", today) for c in cats]
    urls += [(base + "/p/" + p["id"] + "/", p["vdate"] or today) for p in places]
    items = "".join("<url><loc>%s</loc><lastmod>%s</lastmod></url>" % (esc(u), d.isoformat()) for u, d in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + items + "</urlset>\n")


def write(rel_path, content):
    p = OUT / rel_path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", help="YYYY-MM-DD (للاختبار فقط)")
    ap.add_argument("--local", action="store_true", help="معاينة محلية: روابط نسبية بلا مسار الموقع")
    args = ap.parse_args()
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()

    cfg = dict(DEFAULT_CFG)
    cfg_path = ROOT / "config.json"
    if cfg_path.exists():
        cfg.update(json.loads(cfg_path.read_text(encoding="utf-8")))
    if args.local:
        cfg["base_url"] = ""
    import os
    if os.environ.get("NUMBERS_SECRET"):
        cfg["numbers_secret"] = os.environ["NUMBERS_SECRET"]

    warnings = []
    warn = warnings.append
    if not cfg.get("contact_email") and not cfg.get("contact_whatsapp"):
        warn("config.json: لا بريد ولا واتساب — لن تظهر وسائل التواصل")

    places = load_places(cfg, today, warn)
    cats = groups(places, cfg)

    if OUT.exists():
        if not (OUT / MARKER).exists():
            sys.exit("المجلد site موجود ولم ينشئه هذا السكربت — لن أحذفه.")
        shutil.rmtree(OUT)
    OUT.mkdir()
    write(MARKER, "generated by build.py - do not edit by hand\n")
    write(".nojekyll", "")
    for f in ("styles.css", "app.js"):
        src = ASSETS / f
        if src.exists():
            write("assets/" + f, src.read_text(encoding="utf-8"))

    write("index.html", page(cfg, cfg["home_title"], cfg["home_intro"] or cfg["tagline"], "/",
                             home_body(cfg, places, cats, today),
                             ld={"@context": "https://schema.org", "@type": "WebSite", "name": cfg["site_name"],
                                 "inLanguage": "ar", "url": cfg["base_url"].rstrip("/") + "/"}))
    write("search/index.html", page(cfg, "كل الأنشطة والخدمات في تطوان",
                                    "ابحث في %d نشاطا وخدمة في تطوان حسب التصنيف والمنطقة." % len(places),
                                    "/search/", search_body(cfg, places, cats)))
    write("offers/index.html", page(cfg, "العروض والتخفيضات في تطوان",
                                    "عروض الأنشطة في تطوان، مكتوبة من أصحابها مع تاريخ انتهاء.",
                                    "/offers/", offers_body(cfg, places)))
    write("about/index.html", page(cfg, "عن دليل تطوان وشارات التحقق",
                                   "كيف نتحقق من المعلومات، وماذا تعني كل شارة، ومتى تكون المعلومة قديمة.",
                                   "/about/", about_body(cfg, places)))
    write("policy/index.html", page(cfg, "سياسة البيانات — دليل تطوان",
                                    "ما ننشره من معطيات مهنية، ومن أين جاء، وكيف تطلب تصحيحه أو حذفه وفق القانون 09-08.",
                                    "/policy/", policy_body(cfg, places)))
    garde = json.loads((ROOT / "garde.json").read_text(encoding="utf-8")) if (ROOT / "garde.json").exists() else {}
    write("garde/index.html", page(cfg, "صيدليات الحراسة اليوم في تطوان",
                                   "حالة لائحة حراسة صيدليات تطوان اليوم: ننشرها فقط بعد التحقق من مصدرين، وإلا نوضح ذلك ونعطي رقم النقابة.",
                                   "/garde/", garde_body(cfg, garde, today)))
    write("submit/index.html", page(cfg, "أضف نشاطك أو صحّح بياناتك — دليل تطوان",
                                    "أرسل بيانات نشاطك أو تصحيحا لمعلومة منشورة في دليل تطوان.",
                                    "/submit/", submit_body(cfg), noindex=True))
    write("404.html", page(cfg, "الصفحة غير موجودة", "الصفحة غير موجودة.", "/404.html",
                           notfound_body(cfg), noindex=True))

    for c in cats:
        write("c/%s/index.html" % c["slug"], page(
            cfg, "%s في تطوان — %d نشاطا | دليل تطوان" % (c["name"], len(c["items"])),
            "%s في تطوان: %d نشاطا مع العنوان ورقم التواصل ومواعيد العمل وتاريخ مراجعة كل معلومة."
            % (c["name"], len(c["items"])),
            "/c/%s/" % c["slug"], category_body(cfg, c, cats, places)))

    for p in places:
        desc = " · ".join(x for x in [p["cat"]["name"], p["sub"], p["neighborhood"], p["address"]] if x)
        write("p/%s/index.html" % p["id"], page(
            cfg, "%s — %s في تطوان | دليل تطوان" % (p["name_ar"], p["cat"]["name"]),
            (desc or p["name_ar"])[:158], "/p/%s/" % p["id"], business_body(cfg, p, places),
            ld={"@context": "https://schema.org", "@type": "LocalBusiness", "name": p["name_ar"],
                "url": cfg["base_url"].rstrip("/") + "/p/%s/" % p["id"],
                "address": {"@type": "PostalAddress", "addressLocality": "تطوان", "addressCountry": "MA",
                            **({"streetAddress": p["address"]} if p["address"] else {})},
                **({"telephone": "+" + p["tel"]} if p["tel"] else {}),
                **({"sameAs": p["website"]} if p["website"] else {})}))

    stats = {}
    if (ROOT / "stats.json").exists():
        try:
            stats = json.loads((ROOT / "stats.json").read_text(encoding="utf-8"))
        except ValueError:
            warn("stats.json غير صالح — تُعرض صفحة الأرقام بلا بيانات")
    write("numbers/index.html", page(cfg, "أرقام النشاط — دليل تطوان",
                                     "ما نعدّه لكل نشاط: نقرات الاتصال والواتساب والخريطة، بلا كوكيز ولا معطى شخصي.",
                                     "/numbers/", numbers_body(cfg, stats, places)))
    made = 0
    for p in places:
        st = (stats.get("items") or {}).get(p["id"])
        tok = owner_token(cfg, p["id"])
        if not st or not tok:
            continue
        write("numbers/%s-%s/index.html" % (p["id"], tok), page(
            cfg, "أرقام " + p["name_ar"], "صفحة أرقام خاصة بهذا النشاط.", "/numbers/",
            owner_numbers_body(cfg, p, st), noindex=True))
        made += 1

    write("sitemap.xml", sitemap(cfg, cats, places, today))

    data = [{"id": p["id"], "n": p["name_ar"], "c": p["cat"]["slug"], "cn": p["cat"]["name"],
             "a": p["neighborhood"], "ad": p["address"], "d": p["desc"], "s": p["sub"],
             "t": p["phone"], "v": p["vdate"].isoformat() if p["vdate"] else "",
             "vt": p["vtype"], "sp": p["sponsored"], "h": p["hours"]}
            for p in places]
    write("data/index.json", json.dumps({"items": data, "cats": [{"slug": c["slug"], "name": c["name"]} for c in cats]},
                                        ensure_ascii=False, separators=(",", ":")))
    write("garde.json", json.dumps(garde, ensure_ascii=False, indent=1))

    queue = []
    for p in places:
        if p["vtype"] == "human" and not p["stale"]:
            continue
        reason = "لم يُتحقق منه بعد" if p["vtype"] == "none" else (
            "مراجعة آلية فقط (%s)" % p["vdate"] if p["vtype"] == "auto" else "تحقق بشري قديم (%d يوما)" % p["age"])
        rank = 0 if p["vtype"] == "none" else (1 if p["vtype"] == "auto" else 2)
        queue.append(((not p["sponsored"], rank, -(p["age"] or 0)), p, reason))
    queue.sort(key=lambda t: t[0])
    budget = int(cfg.get("weekly_call_budget", 9))
    lines = ["# اتصل بهؤلاء هذا الأسبوع (%d من %d تحتاج تحققا) — %s" % (min(budget, len(queue)), len(queue), today), ""]
    for i, (_, p, reason) in enumerate(queue[:budget], start=1):
        lines.append("%d. %s%s — %s — %s" % (i, "[مُموَّل] " if p["sponsored"] else "", p["name_ar"],
                                             p["phone"] or "لا يوجد رقم", reason))
    (ROOT / "calls_this_week.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("تم بناء %d صفحة نشاط و %d صفحة تصنيف في site/ (التاريخ المرجعي %s)" % (len(places), len(cats), today))
    print("صفحات أرقام أصحاب الأنشطة: %d" % made)
    if warnings:
        print("\nتنبيهات (%d):" % len(warnings))
        for w in warnings:
            print(" -", w)


if __name__ == "__main__":
    main()
