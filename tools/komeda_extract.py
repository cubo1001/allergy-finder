"""コメダ珈琲店のアレルギー情報（公式サイトの検索API）を共通JSONに変換する。
usage: komeda_extract.py <out.json>
メニュー一覧 → 各メニューのアレルゲン（is_allergy）と注記（「◯◯」を含む商品と同じ器具…）を取得する。
"""
import sys, re, json, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
out = sys.argv[1]
API = "https://eu.komeda.co.jp/v1/hp/"
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.komeda.co.jp/"}
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
ALIAS = {"乳成分": "乳", "落花生（ピーナッツ）": "落花生", "キウイ": "キウイフルーツ"}
def get(path):
    return json.load(urllib.request.urlopen(urllib.request.Request(API + path, headers=H), timeout=60))
# 「卵を含む」「卵を含まない」の検索結果を合わせると全メニューになる
menus = {}
for flg in ("true", "false"):
    for c in get(f"allergy/search?component_id=1&component_flg={flg}&brand_id=1")["categories"]:
        for m in c["menus"]: menus.setdefault(m["id"], (m["display_name"], c["display_name"]))
    time.sleep(1)
print("menus", len(menus))
items = []
for mid, (name, cat) in menus.items():
    d = get(f"menu-allergy/{mid}"); time.sleep(0.5)
    a = {ALIAS.get(x["name"], x["name"]): "c" for x in d["menu_allergies"] if x["is_allergy"]}
    # 注記の「◯◯」を含む商品と同じ器具/ライン → 混入の可能性
    cm = d.get("allergy_comment") or ""
    for sent in re.split(r"[。\n]", cm):
        if re.search(r"同じ|共用|共通|製造ライン|混入", sent):
            for w in re.findall(r"「([^」]+)」", sent):
                al = ALIAS.get(w, w)
                if al in ALL and al not in a: a[al] = "x"
    a = {k: v for k, v in a.items() if k in ALL}
    items.append({"n": name.replace("　", " "), "c": cat, "a": a})
json.dump({"chain": "komeda", "covered": ALL, "items": items}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("komeda items", len(items))
