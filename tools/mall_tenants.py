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

# data.js にあるチェーンの店は、分類が「フーズ」「食品」でも飲食店として残す（ミスド・サーティワンなど）
import os, unicodedata
def _nrm(t): return re.sub(r"[\s・\-‐－ー〜~!！'’&＆.。、,()（）「」『』®]", "", unicodedata.normalize("NFKC", t or "").lower())
_dj = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data.js")
_ALIASES = [_nrm(a) for c in json.loads(re.search(r"window\.CHAINS = (.*);\n", open(_dj, encoding="utf-8").read()).group(1))
            for a in c["brand"].split("|") + [c["name"]] if len(_nrm(a)) >= 2]
# 持ち帰り中心の食べ物の店（たい焼き・パン・お菓子・惣菜など）はフードコート欄 2 で残す。食品売り場・酒・お茶・雑貨は除く
GROCERY = re.compile(r"スーパー|食料品|酒|リカー|青果|鮮魚|精肉|茶葉|お茶|日本茶|紅茶|ドラッグ|コーヒー豆|輸入食品|乾物|米穀|雑貨")
GROCERY_NAME = re.compile(r"無印良品|カルディ|KALDI|成城石井|まちおか|ルピシア|業務スーパー|やまや|北野エース|ジュピター|マックスバリュ|ダイソー|リトルソウル|コストコ|ドン・キホーテ|うまいもの館|わくわく広場|久世福|富澤商店|LIQUOR|ヤオコー|エブリィビッグデー|BELX|沖縄宝島|水産|グリーン・グルメ|マルシェ|こだわりや|前田園|BREWMASTER|MARKET\s*351|千里屋")
def takeout_ok(name, sub=""): return not GROCERY.search(sub) and not GROCERY_NAME.search(name)
def is_chain(name):
    n = _nrm(name); return any(a in n for a in _ALIASES)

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
        nm_ = html.unescape(nm).strip()
        if not sub.startswith(("グルメ", "スイーツ", "カフェ")): continue
        if EAT.search(sub) or sub.strip() == "グルメ＆フーズ" or is_chain(nm_): fc = 1 if "フードコート" in sub else 0
        elif takeout_ok(nm_, sub): fc = 2   # 「フーズ」だけの店：持ち帰り中心
        else: continue
        res.append([nm_, html.unescape(fl or "").strip(), fc, None])
    title = re.search(r"<title>(.*?)</title>", t, re.S).group(1)
    name = re.search(r"(ららぽーと[^|｜\s]*|LaLaport[^|｜]*)", title); name = name.group(1).strip() if name else slug
    addr = re.search(r"〒\d{3}-\d{4}\s*([^<]+)", t)
    return u, name, addr.group(1).strip() if addr else "", res

RETAIL = re.compile(r"食料品|食品|スーパー|酒|菓子店|ベーカリー$|パン$|和菓子|お茶|茶葉|惣菜|総菜|精肉|鮮魚|青果|物販")
def txt1(x): return html.unescape(re.sub(r"<[^>]+>", "", x or "")).strip()
def zip_addr(t):
    m = re.search(r"〒\s*\d{3}-\d{4}\s*(?:<[^>]+>\s*)*([^<〒]+)", t)
    return re.sub(r"\s+", "", m.group(1)) if m else ""

def ario(site):
    """アリオ: /gourmet に全店。li の class main-foodcourt がフードコート、main-food は食品物販なので除外"""
    u = site.rstrip("/") + "/gourmet"; _, t = get(u); res = []
    for cls, nm in re.findall(r'<li class="([^"]*main-[^"]*)">\s*<a[^>]*href="[^"]+/shop/\d+/?".*?<p class="shop-name">(.*?)</p>', t, re.S):
        main = re.search(r"main-(\S+)", cls).group(1)
        if main == "food" and not is_chain(txt1(nm)):
            if not takeout_ok(txt1(nm)): continue
            res.append([txt1(nm), "", 2, None]); continue   # 食品物販のうち持ち帰りの食べ物の店
        res.append([txt1(nm), "", 1 if main == "foodcourt" else 0, None])
    title = txt1(re.search(r"<title>(.*?)</title>", t, re.S).group(1))
    name = re.search(r"アリオ\S*?(?=[\s|｜]|$)|Ario\S*", title); name = name.group(0) if name else title
    _, top = get(site); return u, name, zip_addr(top), res

def aeontown(slug):
    """イオンタウン: /<slug>/shop/index.html に全店。カテゴリ「グルメ＆フード」だけ。フードコートの区別はない"""
    u = f"https://www.aeontown.co.jp/{slug}/shop/index.html"; _, t = get(u); res = []
    for body in re.split(r'<li class="cmn-card">', t)[1:]:
        cat = re.search(r'class="category-label[^"]*">(.*?)</span>', body, re.S)
        if not cat or "グルメ" not in txt1(cat.group(1)): continue
        sub = txt1((re.search(r'<div class="sub-txt">(.*?)</div>', body, re.S) or [None, ""])[1])
        nm = re.search(r'<div class="main-txt">(.*?)</div>', body, re.S)
        if not nm: continue
        fc = 1 if "フードコート" in sub else None
        if RETAIL.search(sub) and not re.search(r"カフェ|レストラン|フードコート|ファストフード|ファーストフード", sub) and not is_chain(txt1(nm.group(1))):
            if not takeout_ok(txt1(nm.group(1)), sub): continue
            fc = 2
        fl = txt1((re.search(r'<div class="floor">(.*?)</div>', body, re.S) or [None, ""])[1])
        res.append([txt1(nm.group(1)), fl, fc, None])
    _, top = get(f"https://www.aeontown.co.jp/{slug}/index.html")
    m = re.search(r'<p class="address">(.*?)</p>', top, re.S)
    return u, txt1(m.group(1)) if m else zip_addr(top), res

def youme(slug):
    """ゆめタウン（イズミ）: /tenpo/<slug>/shop/food に飲食店。フードコートの区別はない"""
    u = f"https://www.izumi.jp/tenpo/{slug}/shop/food"; _, t = get(u); res = []
    for body in re.split(r'<li class="f_list_shop_01__item">', t)[1:]:
        cats = re.search(r'<ul class="s_category">(.*?)</ul>', body, re.S)
        nm = re.search(r'f_card_shop_01__title">\s*<a[^>]*>(.*?)</a>', body, re.S)
        if not cats or not nm: continue
        fl = re.search(r'<li class="floor">(.*?)</li>', cats.group(1), re.S)
        sub = " ".join(txt1(x) for x in re.findall(r"<li>(.*?)</li>", cats.group(1), re.S))
        fc = 1 if "フードコート" in sub else None
        if RETAIL.search(sub) and not re.search(r"カフェ|レストラン|フードコート", sub) and not is_chain(txt1(nm.group(1))):
            if not takeout_ok(txt1(nm.group(1)), sub): continue
            fc = 2
        res.append([txt1(nm.group(1)), txt1(fl.group(1)) if fl else "", fc, None])
    name = re.search(r'alt="(ゆめタウン[^"]*|ゆめモール[^"]*|LECT[^"]*)"', t)
    return u, name.group(1) if name else slug, zip_addr(t), res

def extra(outp):
    out = []
    _, top = get("https://www.ario.jp/")
    for site in sorted(set(re.findall(r'href="(https://[a-z\-]+\.ario\.jp/)"', top)) - {"https://space.ario.jp/", "https://tenant.ario.jp/"}):
        try: src, name, addr, t = ario(site)
        except Exception as e: print("--", site, e); continue
        print(name, len(t), sum(1 for x in t if x[2] == 1), flush=True); out.append({"mall": name, "addr": addr, "src": src, "t": t}); time.sleep(1)
    _, top = get("https://www.aeontown.co.jp/sclist/index.html")
    for slug, nm in sorted(set(re.findall(r'<a[^>]+href="\.\./([a-z0-9_\-]+)/index\.html"[^>]*>\s*(イオンタウン[^<]*?)\s*<', top))):
        try: src, addr, t = aeontown(slug)
        except Exception as e: print("--", slug, e); continue
        print(nm, len(t), flush=True)
        if t: out.append({"mall": nm.strip(), "addr": addr, "src": src, "t": t})
        time.sleep(1)
    _, top = get("https://www.izumi.jp/tenpo")
    for slug in sorted(set(re.findall(r'href="/tenpo/([a-z0-9_\-]+)"', top))):
        try: src, name, addr, t = youme(slug)
        except Exception as e: print("--", slug, e); continue
        if not name.startswith(("ゆめタウン", "ゆめモール", "LECT")): continue
        print(name, len(t), flush=True)
        if t: out.append({"mall": name, "addr": addr, "src": src, "t": t})
        time.sleep(1)
    json.dump(out, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("malls", len(out), "tenants", sum(len(m["t"]) for m in out))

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

def lalaport_all(outp):
    out = []
    _, top = get("https://mitsui-shopping-park.com/lalaport/")
    for slug in sorted(set(re.findall(r'href="/lalaport/([a-z0-9\-]+)/"', top)) - {"special", "common"}):
        try: src, name, addr, t = lalaport(slug)
        except Exception as e: print("--", slug, e); continue
        print(name, len(t), sum(1 for x in t if x[2] == 1), flush=True)
        out.append({"mall": name, "addr": addr, "src": src, "t": t}); time.sleep(1)
    json.dump(out, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("malls", len(out), "tenants", sum(len(m["t"]) for m in out))

if sys.argv[1] == "--extra": extra(sys.argv[2])
elif sys.argv[1] == "--lalaport": lalaport_all(sys.argv[2])
else: main()
