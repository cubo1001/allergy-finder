"""イオンモール・ららぽーとの公式サイトから飲食テナント一覧を集める。 usage: mall_tenants.py <aeon_malls.json> <out.json> [only_prefix]
入力 aeon_malls.json: [[モール名, 公式サイトURL, 住所], ...]（www.aeonmall.com の施設一覧から作成）
出力: [{"mall": 名前, "addr": 住所, "src": URL, "t": [[店名, フロア, フードコート(1/0/None), キッズメニュー(1/0/None)], ...]}]
- イオンモール（*.aeonmall.jp）: sitemap.xml の /gourmet/ 各ページ（サーバー描画）から 名前・フロア・カテゴリ（フードコート）・キッズメニュー
- イオン（www.aeon.jp/sc/）: /shop/ ページのカテゴリ「グルメ」の店（フードコートの区別なし）
- ららぽーと: /lalaport/<館>/shopguide/ の「グルメ＆フーズ」のうち飲食店（カテゴリに「フードコート」があればフードコート）
ブラウザ同様に公開ページを読むだけ。APIを直接叩くと拒否されるため使わない。間隔をあけて取得する。
"""
import sys, re, json, time, html, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36", "Accept-Language": "ja"}

def get(u, tries=3):
    for a in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40)
            return r.geturl(), r.read().decode("utf-8", "replace")
        except Exception as e:
            if a == tries - 1: raise
            time.sleep(3 * (a + 1))

def nuxt(page):
    """Nuxt の __NUXT_DATA__（参照番号つき配列）を普通のオブジェクトに戻す"""
    m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not m: return None
    d = json.loads(m.group(1)); memo = {}
    def r(i, depth=0):
        if i in memo: return memo[i]
        if depth > 60: return None
        v = d[i]
        if isinstance(v, list):
            if v and isinstance(v[0], str) and v[0] in ("Reactive", "ShallowReactive", "Ref", "ShallowRef", "NuxtError"):
                out = r(v[1], depth + 1) if len(v) > 1 else None
            elif v and isinstance(v[0], str) and v[0] in ("Set", "Map", "Date", "EmptyRef", "EmptyShallowRef"):
                out = None
            else:
                out = [r(x, depth + 1) if isinstance(x, int) and not isinstance(x, bool) else x for x in v]
        elif isinstance(v, dict):
            out = {k: (r(x, depth + 1) if isinstance(x, int) and not isinstance(x, bool) else x) for k, x in v.items()}
        else:
            out = v
        memo[i] = out
        return out
    return r(0)

def strings(x):
    if isinstance(x, str): return [x]
    if isinstance(x, dict): return [s for k, v in x.items() if k in ("name", "nameJa", "label", "title") for s in strings(v)] or [s for v in x.values() for s in strings(v)]
    if isinstance(x, list): return [s for v in x for s in strings(v)]
    return []

def find_tenant(o):
    if isinstance(o, dict):
        if "tenantCategory" in o and "name" in o and "floors" in o: return o
        for v in o.values():
            t = find_tenant(v)
            if t: return t
    elif isinstance(o, list):
        for v in o:
            t = find_tenant(v)
            if t: return t
    return None

def aeonmall(site):
    base, _ = get(site); base = re.match(r"https?://[^/]+", base).group(0)
    _, sm = get(base + "/sitemap.xml")
    urls = sorted(set(u for u in re.findall(r"<loc>(.*?)</loc>", sm) if re.search(r"/gourmet/[0-9a-f-]{20,}", u)))
    def one(u):
        time.sleep(0.4)
        try:
            t = find_tenant(nuxt(get(u)[1]))
        except Exception as e:
            print("  !", u, e); return None
        if not t: return None
        cat = strings(t.get("tenantCategory")); fl = " ".join(strings(t.get("floors"))[:2]); area = " ".join(strings(t.get("area"))[:1])
        return [html.unescape(t["name"]).strip(), (area + " " + fl).strip(), 1 if any("フードコート" in c for c in cat) else 0,
                1 if t.get("isKidsMenu") is True else 0 if t.get("isKidsMenu") is False else None]
    with ThreadPoolExecutor(3) as ex: res = [x for x in ex.map(one, urls) if x]
    return base, res

def aeonjp(site):
    u = site.rstrip("/") + "/shop/"
    _, t = get(u); res = []
    for cat, fl, body in re.findall(r'<li class="shop-card"[^>]*data-cat="([^"]*)"[^>]*data-floor="([^"]*)"[^>]*>(.*?)</li>', t, re.S):
        if "グルメ" not in html.unescape(cat): continue
        nm = re.search(r'<div class="nm">(.*?)</div>', body, re.S); meta = re.search(r'<span class="meta">(.*?)</span>', body, re.S)
        if not nm: continue
        sub = html.unescape(meta.group(1)) if meta else ""
        if re.search(r"食料品|食品|スーパー|酒|菓子店|ベーカリー|パン|和菓子|洋菓子|お茶|茶葉|惣菜", sub) and not re.search(r"カフェ|レストラン|フードコート", sub): continue
        res.append([html.unescape(re.sub(r"<[^>]+>", "", nm.group(1))).strip(), fl, 1 if "フードコート" in sub else None, None])
    return u, res

EAT = re.compile(r"フードコート|洋食|和食|中華|アジア|カフェ|ファーストフード|ダイニング|レストラン|スイーツ")
def lalaport(slug):
    u = f"https://mitsui-shopping-park.com/lalaport/{slug}/shopguide/"
    _, t = get(u); res = []
    for nm, sub, fl in re.findall(r'<dt class="box-ttl">(.*?)</dt>\s*<dd class="box-sub">(.*?)</dd>\s*(?:<dd class="box-dtl ico-floor">(.*?)</dd>)?', t, re.S):
        sub = html.unescape(sub)
        if not sub.startswith(("グルメ", "スイーツ", "カフェ")) or not EAT.search(sub): continue
        res.append([html.unescape(nm).strip(), html.unescape(fl or "").strip(), 1 if "フードコート" in sub else 0, None])
    title = re.search(r"<title>(.*?)</title>", t, re.S).group(1)
    name = re.search(r"(ららぽーと[^|｜\s]*|LaLaport[^|｜]*)", title); name = name.group(1).strip() if name else slug
    addr = re.search(r"〒\d{3}-\d{4}\s*([^<]+)", t)
    return u, name, addr.group(1).strip() if addr else "", res

def main():
    malls = json.load(open(sys.argv[1], encoding="utf-8")); out = []; only = sys.argv[3] if len(sys.argv) > 3 else ""
    for name, site, addr in malls:
        if not re.search(r"イオンモール|イオンレイクタウン|イオン.*ショッピングセンター|mozo|umie|THE OUTLETS", name) or not site: continue
        if only and not name.startswith(only): continue
        try:
            if "aeon.jp/sc/" in site: src, t = aeonjp(site)
            else: src, t = aeonmall(site)
        except Exception as e:
            print("--", name, site, e); continue
        print(name, len(t), sum(1 for x in t if x[2] == 1), flush=True)
        out.append({"mall": name, "addr": addr, "src": src, "t": t})
    if not only:
        _, top = get("https://mitsui-shopping-park.com/lalaport/")
        for slug in sorted(set(re.findall(r'href="/lalaport/([a-z0-9\-]+)/"', top)) - {"special", "common"}):
            try:
                src, name, addr, t = lalaport(slug)
            except Exception as e:
                print("--", slug, e); continue
            print(name, len(t), sum(1 for x in t if x[2] == 1), flush=True)
            out.append({"mall": name, "addr": addr, "src": src, "t": t}); time.sleep(1)
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("malls", len(out), "tenants", sum(len(m["t"]) for m in out))

main()
