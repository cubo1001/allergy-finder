"""公式サイトのHTML表を共通JSONに変換する。 usage: html_extract.py <chain> <url> <out.json>
対応: matsuya（○/△の表）, ringer（class名で記号）, hidakaya（アレルゲン名の列挙）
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

req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
s = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
s = re.sub(r"<script.*?</script>", "", s, flags=re.S)
items, covered = {}, set()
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
json.dump({"chain": chain, "covered": sorted(covered), "no_contam": chain == "hidakaya", "items": list(items.values())},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(chain, "items", len(items), "covered", len(covered))
