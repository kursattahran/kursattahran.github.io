#!/usr/bin/env python3
"""Her yazı için ayrı bir sayfa (yazi/<adres>/index.html), 404.html ve sitemap.xml üretir.

Tek kaynak index.html'dir: yazılar oradaki `const D=[...]` listesinden okunur.
Yeni yazı eklemek için yalnızca index.html'i güncelleyip GitHub'a yüklemek yeter.
Yalnızca Python standart kütüphanesini kullanır. Depo kökünde çalıştırılır:  python3 tools/build_pages.py
"""
import html, json, re, shutil, sys
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://kursattahran.github.io"
CATS = {"siir": "Şiirler", "nesir": "Nesirler", "sarki": "Şarkı Sözleri", "duz": "Düz Yazılar"}
TUR = {"siir": "şiiri", "nesir": "nesiri", "sarki": "şarkı sözü", "duz": "düz yazısı"}
GENRE = {"siir": "Şiir", "nesir": "Nesir", "sarki": "Şarkı sözü", "duz": "Düz yazı"}
AUTHOR = "Kürşat Tahran"
esc = lambda s: html.escape(s, quote=True)
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # Pillow yoksa paylaşım kartları atlanır, site yine çalışır
    Image = None

src = (ROOT / "index.html").read_text(encoding="utf-8")
m = re.search(r"const D=(.*?),C=\{siir", src, re.S)
if not m:
    sys.exit("index.html içinde yazı listesi (const D=...) bulunamadı.")
D = json.loads(m.group(1))
css = re.search(r"<style>(.*?)</style>", src, re.S).group(1)
font = re.search(r'(<link rel="preconnect" href="https://fonts.googleapis.com">.*?rel="stylesheet">)', src, re.S)
font = font.group(1) if font else ""
sm = re.search(r'<meta name="sayac" content="([^"]*)"', src)
SAYAC = sm.group(1).strip() if sm else ""   # GoatCounter kodu: index.html içindeki <meta name="sayac"> değeri
ytm = re.search(r"const yt=\{(.*?)\}\[o\.t\]", src)
YT = {a or b: c for a, b, c in re.findall(r"(?:'([^']+)'|(\w+)):'([^']+)'", ytm.group(1))} if ytm else {}


def slug(s):
    s = s.replace("İ", "i").replace("I", "ı").lower()
    s = s.translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


seen, SL = {}, []
for o in D:  # index.html içindeki ID üretimiyle birebir aynı
    s = slug(o["t"]) + "-" + re.sub(r"\D", "", o["d"])
    seen[s] = seen.get(s, 0) + 1
    SL.append(s if seen[s] == 1 else f"{s}-{seen[s]}")


FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"]


def font(i, size):
    try:
        return ImageFont.truetype(FONTS[i], size)
    except Exception:
        return ImageFont.load_default(size)


def wrap(draw, text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if draw.textlength(t, font=f) <= width:
            line = t
        else:
            if line:
                out.append(line)
            line = w
    return out + ([line] if line else [])


def card(o, path):
    """Görseli olmayan yazılar için 1200x630 paylaşım kartı."""
    im = Image.new("RGB", (1200, 630), "#150f20")
    d = ImageDraw.Draw(im)
    for y in range(630):  # hafif geçiş
        k = y / 630
        d.line([(0, y), (1200, y)], fill=(int(21 + 14 * k), int(15 + 10 * k), int(32 + 22 * k)))
    d.rectangle([60, 60, 1140, 570], outline="#3a2d55", width=2)
    ft, fb, fs = font(0, 64), font(1, 33), font(1, 26)
    y = 100
    for l in wrap(d, o["t"], ft, 1000)[:2]:
        d.text((100, y), l, font=ft, fill="#f0d27a"); y += 80
    d.line([(100, y + 6), (460, y + 6)], fill="#9d91b0", width=2)
    y += 36
    lines = [t for t in o["x"].split("\n") if t.strip() and not re.match(r"^\[.*\]$", t.strip())]
    shown = []
    for t in lines:
        shown += wrap(d, t.strip(), fb, 1000)
        if len(shown) >= 6:
            break
    cut = len(shown) > 6 or len(lines) > 6
    for i, l in enumerate(shown[:6]):
        if i == 5 and cut:
            l = l.rstrip(" ,;.") + "…"
        d.text((100, y), l, font=fb, fill="#ece5d6"); y += 46
    d.text((100, 520), AUTHOR + "  ·  kursattahran.github.io", font=fs, fill="#9d91b0")
    im.save(path, "JPEG", quality=88)


def iso(d):
    g, a, y = d.split(".")
    return f"{y}-{a}-{g}"


def nav(cur):
    items = [("/", "Ana Sayfa", None)] + [(f"/#{k}", v, k) for k, v in CATS.items()] + [("/#uzak", "UZAK", None), ("/#hakkimda", "Hakkımda", None)]
    cur_attr = ' aria-current="page"'
    return "".join('<a href="%s"%s>%s</a>' % (h, cur_attr if (k and k == cur) else "", t) for h, t, k in items)


def shell(title, desc, canon, body, head_extra="", script="", robots="index,follow"):
    counter = f'<script async src="//gc.zgo.at/count.js" data-goatcounter="https://{SAYAC}.goatcounter.com/count"></script>' if SAYAC else ""
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}"><link rel="canonical" href="{canon}"><meta name="robots" content="{robots}"><meta name="theme-color" content="#150f20">
<link rel="alternate" type="application/rss+xml" title="Kürşat Tahran" href="/rss.xml">
{head_extra}
{font}
<style>{css}</style></head><body><a class="skip" href="#icerik">İçeriğe geç</a><main>
<nav aria-label="Ana menü">{{NAV}}</nav>{body}
</main>{script}{counter}</body></html>
"""


def page(i, o):
    c, sl = o["c"], SL[i]
    L = [x for x in D if x["c"] == c]
    k = L.index(o)
    url = f"{BASE}/yazi/{sl}/"
    first = [t for t in o["x"].split("\n") if t.strip()][0]
    desc = f"“{o['t']}”, {AUTHOR}’ın {TUR[c]}. {first}…"
    img_abs = ""
    parts = [f'<div id="icerik" tabindex="-1"><a href="/#{c}">{CATS[c]}</a><h1 class="t">{esc(o["t"])}</h1><p>{o["d"]}</p>']
    im = o.get("img", "")
    card_abs = ""
    if not (im and not im.startswith("data:")) and Image:
        cp = ROOT / "assets" / "kartlar"
        cp.mkdir(parents=True, exist_ok=True)
        card(o, cp / f"{sl}.jpg")
        card_abs = f"{BASE}/assets/kartlar/{sl}.jpg"
    if im and not im.startswith("data:"):
        path = "/" + im.lstrip("/")
        img_abs = BASE + path
        wh = f' width="{o["iw"]}" height="{o["ih"]}"' if o.get("iw") else ""
        parts.append(f'<img class="art" src="{path}" alt="“{esc(o["t"])}” adlı yazının görseli"{wh} loading="lazy" decoding="async">')
    parts.append(f'<div class="x" id="metin">{html.escape(o["x"], quote=False)}</div>')
    yt = YT.get(o["t"])
    if c == "sarki" and yt:
        parts.append(f'<p></p><a href="https://youtu.be/{esc(yt)}" target="_blank" rel="noopener" aria-label="Şarkıyı YouTube’da dinle (yeni sekmede açılır)">Şarkıyı YouTube’da dinle</a>')
    if o.get("ig"):
        parts.append(f'<p><a href="{esc(o["ig"])}" target="_blank" rel="noopener" aria-label="Instagram’da görseliyle gör (yeni sekmede açılır)">Instagram’da görseliyle gör</a></p>')
    parts.append('<p><button type="button" class="btn" id="kucult" aria-label="Yazıyı küçült">A−</button><button type="button" class="btn" id="buyut" aria-label="Yazıyı büyüt">A+</button><button type="button" class="btn" id="paylas">Paylaş</button><button type="button" class="btn" id="kopya">Metni kopyala</button><button type="button" class="btn" id="rastgele">Rastgele bir yazı</button></p>')
    prev = f'<a href="/yazi/{SL[D.index(L[k-1])]}/">Önceki: {esc(L[k-1]["t"])}</a>' if k > 0 else "<span></span>"
    nxt = f'<a href="/yazi/{SL[D.index(L[k+1])]}/">Sonraki: {esc(L[k+1]["t"])}</a>' if k + 1 < len(L) else ""
    parts.append(f'<div class="row">{prev}{nxt}</div>')
    parts.append('<p>Yeni yazılar için: <a href="https://www.instagram.com/kursatttahran/" target="_blank" rel="noopener" aria-label="Instagram (yeni sekmede açılır)">Instagram</a> · <a href="https://www.youtube.com/@KursatTahran" target="_blank" rel="noopener" aria-label="YouTube (yeni sekmede açılır)">YouTube</a> · <a href="/rss.xml">RSS</a></p></div>')
    graph = [
        {"@type": "CreativeWork", "@id": url + "#eser", "name": o["t"], "genre": GENRE[c], "inLanguage": "tr", "datePublished": iso(o["d"]),
         "author": {"@type": "Person", "name": AUTHOR, "url": BASE + "/"}, "url": url, "text": o["x"], "isPartOf": {"@type": "WebSite", "url": BASE + "/", "name": AUTHOR}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Ana Sayfa", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": CATS[c], "item": f"{BASE}/#{c}"},
            {"@type": "ListItem", "position": 3, "name": o["t"], "item": url}]}]
    if img_abs:
        graph[0]["image"] = img_abs
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    head = (f'<meta property="og:type" content="article"><meta property="og:site_name" content="{AUTHOR}"><meta property="og:locale" content="tr_TR">'
            f'<meta property="og:url" content="{url}"><meta property="og:title" content="{esc(o["t"])} | {AUTHOR}"><meta property="og:description" content="{esc(desc)}">'
            f'<meta property="og:image" content="{img_abs or card_abs or BASE + "/paylasim.jpg"}"><meta name="twitter:card" content="summary_large_image">'
            f'<meta name="twitter:title" content="{esc(o["t"])} | {AUTHOR}"><meta name="twitter:description" content="{esc(desc)}"><meta name="twitter:image" content="{img_abs or card_abs or BASE + "/paylasim.jpg"}">'
            f'<script type="application/ld+json">{ld}</script>')
    script = ("<script>(function(){var c=document.getElementById('icerik'),fs=1;try{fs=+localStorage.getItem('boyut')||1}catch(e){}"
              "function z(d){fs=Math.min(1.4,Math.max(.85,fs+d));c.style.setProperty('--fs',fs+'em');try{localStorage.setItem('boyut',fs)}catch(e){}}z(0);"
              "document.getElementById('kucult').onclick=function(){z(-.1)};document.getElementById('buyut').onclick=function(){z(.1)};"
              "var ps=document.getElementById('paylas');ps.onclick=function(){var t=document.querySelector('h1').textContent,u=location.href.split('#')[0];if(navigator.share){navigator.share({title:t+' | Kürşat Tahran',text:t+' — Kürşat Tahran',url:u}).catch(function(){})}else{navigator.clipboard.writeText(u).then(function(){ps.textContent='Bağlantı kopyalandı'},function(){ps.textContent='Kopyalanamadı'})}};"
              "var k=document.getElementById('kopya');k.onclick=function(){navigator.clipboard.writeText(document.querySelector('h1').textContent+'\\n\\n'+document.getElementById('metin').textContent+'\\n\\n" + AUTHOR + "').then(function(){k.textContent='Kopyalandı'},function(){k.textContent='Kopyalanamadı'})};"
              "var A=" + json.dumps(SL) + ";document.getElementById('rastgele').onclick=function(){location.href='/yazi/'+A[Math.random()*A.length|0]+'/'};})();</script>")
    return shell(f"{o['t']} | {AUTHOR}", desc, url, "".join(parts), head, script).replace("{NAV}", nav(c))


out = ROOT / "yazi"
if out.exists():
    shutil.rmtree(out)
if (ROOT / "assets" / "kartlar").exists():
    shutil.rmtree(ROOT / "assets" / "kartlar")
for i, o in enumerate(D):
    p = out / SL[i]
    p.mkdir(parents=True)
    (p / "index.html").write_text(page(i, o), encoding="utf-8")

nf = shell("Sayfa bulunamadı | " + AUTHOR, "Aradığınız sayfa bulunamadı.", BASE + "/404.html",
           '<div id="icerik" tabindex="-1"><h1 class="t">Sayfa bulunamadı</h1><p>Aradığınız sayfa yok ya da taşınmış olabilir.</p><p><a href="/">Ana sayfaya dön</a></p></div>',
           robots="noindex").replace("{NAV}", nav(None))
(ROOT / "404.html").write_text(nf, encoding="utf-8")

urls = [f"  <url>\n    <loc>{BASE}/</loc>\n    <lastmod>{date.today().isoformat()}</lastmod>\n  </url>"]
urls += [f"  <url>\n    <loc>{BASE}/yazi/{SL[i]}/</loc>\n    <lastmod>{iso(o['d'])}</lastmod>\n  </url>" for i, o in enumerate(D)]
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
def rfc(d):
    g, a, y = map(int, d.split("."))
    return format_datetime(datetime(y, a, g, 12, 0, tzinfo=timezone.utc))


newest = sorted(range(len(D)), key=lambda i: iso(D[i]["d"]), reverse=True)[:40]
items = []
for i in newest:
    o = D[i]
    body = html.escape(o["x"], quote=False).replace("\n\n", "</p><p>").replace("\n", "<br>")
    items.append(
        f"    <item>\n      <title>{html.escape(o['t'], quote=False)}</title>\n      <link>{BASE}/yazi/{SL[i]}/</link>\n"
        f"      <guid isPermaLink=\"true\">{BASE}/yazi/{SL[i]}/</guid>\n      <pubDate>{rfc(o['d'])}</pubDate>\n      <category>{CATS[o['c']]}</category>\n"
        f"      <description><![CDATA[<p>{body}</p>]]></description>\n    </item>")
rss = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n  <channel>\n'
       f"    <title>{AUTHOR}</title>\n    <link>{BASE}/</link>\n    <description>Kürşat Tahran’ın şiirleri, nesirleri, şarkı sözleri ve düz yazıları.</description>\n    <language>tr</language>\n"
       f'    <atom:link href="{BASE}/rss.xml" rel="self" type="application/rss+xml"/>\n    <lastBuildDate>{format_datetime(datetime.now(timezone.utc))}</lastBuildDate>\n'
       + "\n".join(items) + "\n  </channel>\n</rss>\n")
(ROOT / "rss.xml").write_text(rss, encoding="utf-8")
print(f"{len(D)} yazı sayfası, 404.html ve sitemap.xml üretildi.")
