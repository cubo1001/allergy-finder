import sys, json, collections
sys.stdout.reconfigure(encoding="utf-8")
MAP = {"egg":"卵","milk":"乳","wheat":"小麦","buck_wheat":"そば","peanut":"落花生","shrimp":"えび","crab":"かに","walnut":"くるみ","almond":"アーモンド","abalone":"あわび","cuttlefish":"いか","salmon_roe":"いくら","orange":"オレンジ","cashewnut":"カシューナッツ","kiwi_fruit":"キウイフルーツ","beef":"牛肉","sesame":"ごま","salmon":"さけ","mackerel":"さば","soybean":"大豆","chicken":"鶏肉","banana":"バナナ","pork":"豚肉","peach":"もも","yamaimo":"やまいも","apple":"りんご","gelatin":"ゼラチン","macadamia_nuts":"マカダミアナッツ"}
d = json.load(open(sys.argv[1], encoding="utf-8-sig"))["STARBUCKS"]
vals = collections.Counter(); items = {}; upd = ""
for kind in ("food", "beverage"):
    k = d[kind]["kbn_1"]; upd = max(upd, str(k["last_updated"]))
    for cat in k["categories"].values():
        for g in cat["menu_groups"]:
            abm = g.get("allergen_by_milk") or []
            if not abm or not g.get("is_menu_product", True): continue
            base = next((x for x in abm if x.get("_milk_type") in (None, "", "default")), abm[0])
            for key in MAP: vals[base.get(key)] += 1
            a = {MAP[key]: "c" for key in MAP if base.get(key) == 1}
            name = g["product_name_ja"].replace("　", " ")
            if name not in items: items[name] = {"n": name, "c": cat["category_name_ja"], "a": a}
print("value dist", vals)
json.dump({"chain":"starbucks","covered":sorted(set(MAP.values())),"updated":upd,"no_contam":True,"items":list(items.values())}, open(sys.argv[2],"w",encoding="utf-8"), ensure_ascii=False, indent=0)
print("starbucks", len(items), "updated", upd)
