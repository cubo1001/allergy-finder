"""タリーズコーヒーのアレルギー情報（公式サイトのAPI）を共通JSONに変換する。 usage: tullys_extract.py <out.json>
値 1 = 含む。ドリンクはミルクの種類ごとに分け、ホット/アイスは和集合でまとめる。混入の可能性は非公開。
"""
import sys, json, html, re, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
out = sys.argv[1]
KEY = {"egg":"卵","milk":"乳","wheat":"小麦","buckwheat":"そば","peanut":"落花生","shrimp":"えび","crab":"かに","walnut":"くるみ",
       "almond":"アーモンド","abalone":"あわび","squid":"いか","salmon_roe":"いくら","orange":"オレンジ","cashew_nut":"カシューナッツ",
       "kiwi":"キウイフルーツ","beef":"牛肉","sesame":"ごま","salmon":"さけ","mackerel":"さば","soybean":"大豆","chicken":"鶏肉",
       "banana":"バナナ","pork":"豚肉","macadamia_nut":"マカダミアナッツ","peach":"もも","yam":"やまいも","apple":"りんご","gelatin":"ゼラチン"}
items = {}
for kind in ("food", "drink"):
    req = urllib.request.Request(f"https://api.tullys.co.jp/api/allergies/{kind}", headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.tullys.co.jp/"})
    d = json.load(urllib.request.urlopen(req, timeout=60))
    for it in d["items"]:
        name = html.unescape(it["names"]["display"]).strip()
        milk = it["attributes"].get("milk_type") or ""
        if milk and milk != "ー": name += f"（{milk}）"
        cat = re.sub(r"／.*", "", html.unescape(it["item_category"])).strip()
        a = {}
        for g in it["allergens"].values():
            for k, v in g.items():
                al = KEY.get(k.replace("allergy_", ""))
                if al and v == 1: a[al] = "c"
        m = items.setdefault(name, {"n": name, "c": cat, "a": {}})
        m["a"].update(a)
json.dump({"chain": "tullys", "covered": list(KEY.values()), "no_contam": True, "items": list(items.values())},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("tullys items", len(items))
