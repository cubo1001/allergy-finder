"""ビアードパパのアレルギー物質一覧PDF（見出しが縦書きで表になっていない）を共通JSONに変換する。
usage: beardpapa_extract.py <pdf> <out.json>
列の並び（PDFの見出し順）に●の横位置を当てはめる。列からずれた●があれば止める。
"""
import sys, re, json, collections, pdfplumber
sys.stdout.reconfigure(encoding="utf-8")
ORDER = ["小麦", "卵", "乳", "くるみ", "えび", "かに", "そば", "落花生", "オレンジ", "大豆", "バナナ", "マカダミアナッツ", "豚肉", "もも",
         "りんご", "ゼラチン", "ごま", "カシューナッツ", "アーモンド", "あわび", "いか", "いくら", "キウイフルーツ", "牛肉", "鶏肉", "さけ", "さば", "やまいも"]
items, cat = [], ""
with pdfplumber.open(sys.argv[1]) as pdf:
    for pg in pdf.pages:
        hw = [w for w in pg.extract_words() if w["text"].startswith("商品名")]
        if not hw: continue
        # 見出しの「小麦」「やまいも」の位置から列幅を求める（列は等間隔）
        hdr = [c for c in pg.chars if hw[0]["top"] - 60 < c["top"] < hw[0]["top"] + 40]
        def xof(word):
            for i, c in enumerate(hdr):
                if c["text"] == word[0] and all(j < len(hdr) and any(h["text"] == word[k] and abs(h["x0"] - c["x0"]) < 3 and 0 < h["top"] - c["top"] < 12 * k + 4 for h in hdr) for k, j in enumerate(range(1, len(word)), 1)):
                    return (c["x0"] + c["x1"]) / 2
        x0 = xof("小麦"); x1 = xof("やまいも")
        assert x0 and x1, "見出しの位置が取れない"
        step = (x1 - x0) / (len(ORDER) - 1)
        body = sorted((c for c in pg.chars if c["top"] > hw[0]["bottom"] + 20), key=lambda c: c["top"])
        rows = []   # 高さが3pt以内の文字を同じ行にまとめる
        for c in body:
            if rows and c["top"] - rows[-1][-1]["top"] <= 3: rows[-1].append(c)
            else: rows.append([c])
        for cs in rows:
            cs.sort(key=lambda c: c["x0"])
            text = "".join(c["text"] for c in cs)
            name = "".join(c["text"] for c in cs if c["x0"] < x0 - step / 2 and c["text"] != "・").strip()
            dots = [c for c in cs if c["text"] == "●" and x0 - step / 2 <= c["x0"] <= x1 + step / 2]
            if not any(c["text"] == "・" for c in cs) or not name:
                if name and not re.search(r"\d", text) and len(name) < 20: cat = name.strip("【】■ ")
                continue
            a = {}
            for d in dots:
                k = ((d["x0"] + d["x1"]) / 2 - x0) / step; i = round(k)
                assert abs(k - i) < 0.35, f"列からずれた● {name} {k:.2f}"
                a[ORDER[i]] = "c"
            items.append({"n": name.lstrip("・ ").strip(), "c": cat, "a": a})
seen, uniq = set(), []
for it in items:
    if it["n"] not in seen: seen.add(it["n"]); uniq.append(it)
json.dump({"chain": "beardpapa", "covered": ORDER, "items": uniq}, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("beardpapa items", len(uniq))
