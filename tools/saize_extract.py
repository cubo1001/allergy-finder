import sys, json
sys.stdout.reconfigure(encoding="utf-8")
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン","ピスタチオ"]
d = json.load(open(sys.argv[1], encoding="utf-8"))
items = []
for it in sorted(d["body"], key=lambda x: int(x["no"]) if x["no"].isdigit() else 9999):
    a = {x["name"]: "c" for x in it["allergies"] if x["isExist"] and x["name"] in ALL}
    items.append({"n": it["name"], "c": it["category"], "a": a})
json.dump({"chain":"saizeriya","covered":ALL,"updated":d.get("lastModified"),"no_contam":True,"items":items}, open(sys.argv[2],"w",encoding="utf-8"), ensure_ascii=False, indent=0)
print("saizeriya", len(items), [ (i["n"], i["a"]) for i in items if i["n"]=="ミラノ風ドリア"])
