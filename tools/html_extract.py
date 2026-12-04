"""公式サイトのHTML表を共通JSONに変換する。 usage: html_extract.py <chain> <url> <out.json>
対応: matsuya（○/△の表）, ringer（class名で記号）, hidakaya（アレルゲン名の列挙）, dominos（class名で記号。url は + でつなげて複数可）, rairaitei（「品名「小麦」「卵」」の本文）
"""
import sys, re, json, html, unicodedata, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
chain, url, out = sys.argv[1:4]
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
ALIAS = {"カニ":"かに","キウイ":"キウイフルーツ","山芋":"やまいも","乳成分":"乳","乳製品":"乳","小麦粉":"小麦","カシュ|ナッツ":"カシューナッツ","ア|モンド":"アーモンド","落花生(ピーナッツ)":"落花生"}
def T(c): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
def canon(h):
    h = unicodedata.normalize("NFKC", h).replace(" ", "")
    h = ALIAS.get(h, h)
    return h if h in ALL else None

def fetch(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return re.sub(r"<script.*?</script>", "", urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace"), flags=re.S)
pages = [fetch(u) for u in url.split("+")]
s = pages[0]
items, covered = {}, set()
cat = ""
def add(name, cat, a):
    name = re.sub(r"\s+", " ", name).strip()
    if not name: return
    m = items.setdefault(name, {"n": name, "c": cat, "a": {}})
    for k, v in a.items():
        if m["a"].get(k) != "c": m["a"][k] = v

if chain in ("matsuya", "ringer"):
    for tbl in re.findall(r"<table.*?</table>", s, re.S):
        header, cat = None, ""
        for r in re.findall(r"<tr[^>]*>(.*?)</tr>", tbl, re.S):
            raw = re.findall(r"<t[hd]([^>]*)>(.*?)</t[hd]>", r, re.S)
            cells = [T(c) for _, c in raw]
            names = [canon(c) for c in cells]
            if sum(1 for n in names if n) >= 10:
                header = {i: n for i, n in enumerate(names) if n}; covered |= set(header.values())
                if chain == "matsuya": cat = re.sub(r"[（(].*", "", cells[0]).strip()
                continue
            if not header: continue
            if chain == "matsuya":
                if len(cells) <= max(header): continue
                name = re.sub(r"\s*[（(]\d+[）)]\s*$", "", cells[0])   # 「(718)」などカロリー表記を除く
                a = {al: ("c" if cells[i] == "○" else "x") for i, al in header.items() if cells[i] in ("○", "△")}
                add(name, cat, a)
            else:  # ringer: 先頭のthが商品名、以降のtdは class=symbol--c/t/n
                syms = [re.search(r"symbol--([a-z])", attr) for attr, _ in raw]
                tds = [m.group(1) if m else None for m in syms]
                marks = [x for x in tds if x]
                if not cells or len(marks) < 20: continue
                # 記号セルだけを取り出して、見出しの記号列と順番に対応させる
                als = [header[i] for i in sorted(header)]
                a = {al: ("c" if m == "c" else "x") for al, m in zip(als, marks) if m in ("c", "t")}
                add(cells[0], "", a)
elif chain == "hidakaya":
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", s, re.S):
        cs = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)
        if len(cs) != 2: continue
        cat = T(cs[0])
        # 2列目は「メニュー名」と「アレルゲン列挙」が別要素になっている
        parts = [T(p) for p in re.split(r"<br\s*/?>|</p>|</span>|</div>", cs[1]) if T(p)]
        if len(parts) < 1 or cat.startswith("カテゴリー"): continue
        name, rest = parts[0], " ".join(parts[1:])
        if not rest and " " in name: name, rest = name.split(" ", 1)
        a = {}
        for w in re.split(r"[,、，\s]+", rest):
            al = canon(w)
            if al: a[al] = "c"
        covered = set(ALL)
        add(name, re.sub(r"\s*[（(].*", "", cat), a)
elif chain == "rairaitei":
    # 本文テキスト「[ 分類 ] 品名 「小麦」「卵」… 品名 「…」」。調理段階で共有するものも「含まれる」として表示されている
    t = T(re.sub(r"<!--.*?-->", "", s, flags=re.S))   # コメントアウトされた旧メニューは除く
    t = t[t.find("アレルゲンを含む食品について"):]
    cat = ""
    for m in re.finditer(r"\[\s*([^\]]+?)\s*\]|([^「」\[\]]+?)\s*((?:「[^」]+」)+|「\s*」|なし)", t):
        if m.group(1): cat = m.group(1); continue
        name = m.group(2).strip()
        if name.startswith("※") or "について" in name: continue
        a = {}
        for w in re.findall(r"「([^」]+)」", m.group(3)):
            al = canon(w)
            if al: a[al] = "c"
        add(name, cat, a)
    covered = set(ALL)
elif chain == "31ice":
    # 表ごとに見出し（caListLineTitle / caSubListLineTitle）が分類。アレルギー欄は「乳成分・小麦・…」、無しは「ー」
    ALIAS.update({"マカデミアナッツ": "マカダミアナッツ", "リンゴ": "りんご", "モモ": "もも"})
    for m in re.finditer(r'<div class="ca(?:Sub)?ListLineTitle">(.*?)</div>|<table.*?</table>', s, re.S):
        if m.group(1) is not None: cat = T(m.group(1)); continue
        for r in re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(0), re.S):
            cells = [T(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
            cells = [c for c in cells if c]
            if len(cells) < 2 or cells[0] == "商品名": continue
            a = {}
            for w in re.split(r"[・、\s]+", cells[1]):
                al = canon(w)
                if al: a[al] = "c"
                elif w not in ("ー", "-", "－", "") and not w.startswith("※"): print("?? unknown", w, "in", cells[0])
            add(cells[0], cat, a)
    covered = set(ALL)
elif chain == "dominos":
    # 行 = 商品 × 生地。セルの class で記号（Contain=含む、MayContain…=工場・店舗での混入の可能性）、title がアレルゲン名
    ALIAS.update({"エビ": "えび", "アーモンドナッツ": "アーモンド", "リンゴ": "りんご"})
    for pg in pages:
        cat = "ピザ" if "pizzas" in pg[:5000] or "（ピザ）" in pg else "サイド"
        prod = ""
        for r in re.findall(r"<tr[^>]*>(.*?)</tr>", pg, re.S):
            pc = [T(c) for c in re.findall(r'<td[^>]*class="ProductCell[^"]*"[^>]*>(.*?)</td>', r, re.S)]
            cells = re.findall(r'<td[^>]*class="DetailCell AllergenStatus_(\w+)"[^>]*title="([^"]*)"', r)
            if not cells or not pc: continue
            if len(pc) >= 2:
                prod = pc[0] or prod; name = f"{prod}（{pc[1]}）" if pc[1] else prod
            else:
                name = pc[0]
            a = {}
            for st, t in cells:
                al = canon(html.unescape(t)); covered.add(al) if al else None
                if not al or st == "DoesNotContainAllergen": continue
                a[al] = "c" if st == "ContainAllergen" else "x"
            add(name, cat, a)
json.dump({"chain": chain, "covered": sorted(covered), "no_contam": chain in ("hidakaya", "31ice"), "items": list(items.values())},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(chain, "items", len(items), "covered", len(covered))
