import sys, re, html, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, __import__("os").path.dirname(__file__))
s = open(sys.argv[1], encoding="utf-8").read()
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
items = {}; order = []
for m in re.finditer(r"<tr(?: data-kind='([^']*)')?[^>]*>(.*?)</tr>", s, re.S):
    kind, r = m.group(1) or "", m.group(2)
    cells = [re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>","",c))).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
    if len(cells) < 29 or not re.search(r"/products/\d+/", r): continue
    name = cells[0].replace("®","")
    a = {}
    for al, mk in zip(ALL, cells[1:29]):
        if mk in ("●","○"): a[al] = "c"
        elif mk == "▲": a[al] = "x"
    if name not in items: items[name] = {"n": name, "c": kind, "a": a}; order.append(name)
json.dump({"chain":"mcd","covered":ALL,"items":[items[k] for k in order]}, open(sys.argv[2],"w",encoding="utf-8"), ensure_ascii=False, indent=0)
print("mcd items", len(order), "kinds", sorted({items[k]["c"] for k in order}))
