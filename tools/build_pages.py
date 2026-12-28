#!/usr/bin/env python3
"""Her yazı için ayrı bir sayfa (yazi/<adres>/index.html), 404.html ve sitemap.xml üretir.

Tek kaynak index.html'dir: yazılar oradaki `const D=[...]` listesinden okunur.
Yeni yazı eklemek için yalnızca index.html'i güncelleyip GitHub'a yüklemek yeter.
Yalnızca Python standart kütüphanesini kullanır. Depo kökünde çalıştırılır:  python3 tools/build_pages.py
"""
import html, json, re, shutil, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://kursattahran.github.io"
CATS = {"siir": "Şiirler", "nesir": "Nesirler", "sarki": "Şarkı Sözleri", "duz": "Düz Yazılar"}
TUR = {"siir": "şiiri", "nesir": "nesiri", "sarki": "şarkı sözü", "duz": "düz yazısı"}
GENRE = {"siir": "Şiir", "nesir": "Nesir", "sarki": "Şarkı sözü", "duz": "Düz yazı"}
AUTHOR = "Kürşat Tahran"
esc = lambda s: html.escape(s, quote=True)

src = (ROOT / "index.html").read_text(encoding="utf-8")
m = re.search(r"const D=(.*?),C=\{siir", src, re.S)
if not m:
    sys.exit("index.html içinde yazı listesi (const D=...) bulunamadı.")
D = json.loads(m.group(1))
css = re.search(r"<style>(.*?)</style>", src, re.S).group(1)
font = re.search(r'(<link rel="preconnect" href="https://fonts.googleapis.com">.*?rel="stylesheet">)', src, re.S)
font = font.group(1) if font else ""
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


def iso(d):
    g, a, y = d.split(".")
    return f"{y}-{a}-{g}"


def nav(cur):
    items = [("/", "Ana Sayfa", None)] + [(f"/#{k}", v, k) for k, v in CATS.items()] + [("/#uzak", "UZAK", None), ("/#hakkimda", "Hakkımda", None)]
    cur_attr = ' aria-current="page"'
    return "".join('<a href="%s"%s>%s</a>' % (h, cur_attr if (k and k == cur) else "", t) for h, t, k in items)


def shell(title, desc, canon, body, head_extra="", script="", robots="index,follow"):
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}"><link rel="canonical" href="{canon}"><meta name="robots" content="{robots}"><meta name="theme-color" content="#150f20">
{head_extra}
{font}
<style>{css}</style></head><body><a class="skip" href="#icerik">İçeriğe geç</a><main>
<nav aria-label="Ana menü">{{NAV}}</nav>{body}
</main>{script}</body></html>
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
    parts.append('<p><button type="button" class="btn" id="kucult" aria-label="Yazıyı küçült">A−</button><button type="button" class="btn" id="buyut" aria-label="Yazıyı büyüt">A+</button><button type="button" class="btn" id="kopya">Metni kopyala</button><button type="button" class="btn" id="rastgele">Rastgele bir yazı</button></p>')
    prev = f'<a href="/yazi/{SL[D.index(L[k-1])]}/">Önceki: {esc(L[k-1]["t"])}</a>' if k > 0 else "<span></span>"
    nxt = f'<a href="/yazi/{SL[D.index(L[k+1])]}/">Sonraki: {esc(L[k+1]["t"])}</a>' if k + 1 < len(L) else ""
    parts.append(f'<div class="row">{prev}{nxt}</div></div>')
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
            f'<meta property="og:image" content="{img_abs or BASE + "/paylasim.jpg"}"><meta name="twitter:card" content="summary_large_image">'
            f'<meta name="twitter:title" content="{esc(o["t"])} | {AUTHOR}"><meta name="twitter:description" content="{esc(desc)}"><meta name="twitter:image" content="{img_abs or BASE + "/paylasim.jpg"}">'
            f'<script type="application/ld+json">{ld}</script>')
    script = ("<script>(function(){var c=document.getElementById('icerik'),fs=1;try{fs=+localStorage.getItem('boyut')||1}catch(e){}"
              "function z(d){fs=Math.min(1.4,Math.max(.85,fs+d));c.style.setProperty('--fs',fs+'em');try{localStorage.setItem('boyut',fs)}catch(e){}}z(0);"
              "document.getElementById('kucult').onclick=function(){z(-.1)};document.getElementById('buyut').onclick=function(){z(.1)};"
              "var k=document.getElementById('kopya');k.onclick=function(){navigator.clipboard.writeText(document.querySelector('h1').textContent+'\\n\\n'+document.getElementById('metin').textContent+'\\n\\n" + AUTHOR + "').then(function(){k.textContent='Kopyalandı'},function(){k.textContent='Kopyalanamadı'})};"
              "var A=" + json.dumps(SL) + ";document.getElementById('rastgele').onclick=function(){location.href='/yazi/'+A[Math.random()*A.length|0]+'/'};})();</script>")
    return shell(f"{o['t']} | {AUTHOR}", desc, url, "".join(parts), head, script).replace("{NAV}", nav(c))


out = ROOT / "yazi"
if out.exists():
    shutil.rmtree(out)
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
print(f"{len(D)} yazı sayfası, 404.html ve sitemap.xml üretildi.")
