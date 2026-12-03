"""ビッグボーイのアレルゲン情報（公式サイトのJSON）を共通JSONに変換する。 usage: bigboy_extract.py <out.json>
● 含む / △ 混入の可能性。ソースを選ぶメニューは「メニュー名（ソース名）」ごとに本体とソースの和集合にする。
"""
import sys, json, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
out = sys.argv[1]
U = "https://www.bigboyjapan.co.jp/allergen/menu/json/menu.json"
m = json.load(urllib.request.urlopen(urllib.request.Request(U, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))
KEY = {"落花生（ピーナッツ）": "落花生", "キウイ": "キウイフルーツ"}
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
def marks(v):
    a = {}
    for k, x in v.items():
        al = KEY.get(k, k)
        if al not in ALL: continue
        if x == "●": a[al] = "c"
        elif x == "△": a[al] = "x"
    return a
def union(a, b):
    r = dict(a)
    for k, v in b.items():
        if r.get(k) != "c": r[k] = v
    return r
items = {}
for v in sorted(m.values(), key=lambda v: v.get("順番", 0)):
    cat = v["カテゴリ名"][0] if v["カテゴリ名"] else ""
    base = marks(v)
    if v["ソースリスト"]:
        for s in v["ソースリスト"].values():
            n = f'{v["メニュー名"]}（{s["メニュー名"].rstrip("．.")}）'
            items[n] = {"n": n, "c": cat, "a": union(base, marks(s))}
    else:
        n = v["メニュー名"]
        items[n] = {"n": n, "c": cat, "a": union(items[n]["a"], base) if n in items else base}
json.dump({"chain": "bigboy", "covered": ALL, "items": list(items.values())}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("bigboy items", len(items))
