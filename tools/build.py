"""out/*.json をまとめてアプリ用 data.js を作る"""
import sys, json, os, re, html
sys.stdout.reconfigure(encoding="utf-8")
OUT, DEST = sys.argv[1], sys.argv[2]
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
META = [
 # id, 表示名, ジャンル, OSM brand:ja, 公式URL, 元データ更新日, 混入情報の扱い
 ("saizeriya","サイゼリヤ","ファミレス","サイゼリヤ","https://allergy.saizeriya.co.jp/","2026-11-23","原材料のみ掲載（調理器具は共用）"),
 ("gusto","ガスト","ファミレス","ガスト","https://allergy.skylark.co.jp/chart?brand=010016&shop=&usage=1","2026-12-02取得","店内メニュー。公開は特定原材料9品目のみ。選択ソース・ドレッシング等は別記載"),
 ("mcd","マクドナルド","ファストフード","マクドナルド","https://www.mcdonalds.co.jp/quality/allergy_Nutrition/allergy/","2026-12-02取得","揚げ油の原材料も「含む」として扱っています"),
 ("mos","モスバーガー","ファストフード","モスバーガー","https://www.mos.jp/menu/pdf/allergy.pdf","2026-11-11",""),
 ("sushiro","スシロー","回転寿司","スシロー","https://www.akindo-sushiro.co.jp/menu/allergy.html","2026-11-27",""),
 ("kura","くら寿司","回転寿司","くら寿司","https://www.kurasushi.co.jp/common/pdf/kura_allergen.pdf","2026-12-02取得","アーモンド・マカダミアナッツは未掲載"),
 ("hama","はま寿司","回転寿司","はま寿司","https://www.hama-sushi.co.jp/menu/allergen/","2026-12-01",""),
 ("sukiya","すき家","丼・カフェ","すき家","https://images.zensho.co.jp/materials/sukiya/allergen/allergen.pdf","2026-11-25",""),
 ("yoshinoya","吉野家","丼・カフェ","吉野家","https://www.yoshinoya.com/pdf/allergy/","2026-11-26",""),
 ("starbucks","スターバックス","丼・カフェ","スターバックス","https://product.starbucks.co.jp/allergy/allergen/","2026-12-02","ドリンクは標準のミルクでの情報。カスタマイズで変わります"),
]
def clean(n):
    n = html.unescape(n).replace("®","").replace("　"," ")
    n = re.sub(r"\s*※.*$", "", n).strip()
    return n
chains = []; total = 0
for cid, name, genre, brand, url, upd, note in META:
    d = json.load(open(os.path.join(OUT, cid + ".json"), encoding="utf-8"))
    merged = {}
    for it in d["items"]:
        n = clean(it["n"])
        if not n: continue
        m = merged.setdefault(n, {"n": n, "c": it.get("c",""), "a": {}})
        for al, v in it["a"].items():
            if m["a"].get(al) != "c": m["a"][al] = v
    items = []
    for m in merged.values():
        # c: 含む(28品目のindex)、x: 混入の可能性
        items.append([m["n"], m["c"], [ALL.index(a) for a,v in m["a"].items() if v=="c"], [ALL.index(a) for a,v in m["a"].items() if v=="x"]])
    covered = [ALL.index(a) for a in d["covered"] if a in ALL]
    chains.append({"id":cid,"name":name,"genre":genre,"brand":brand,"url":url,"updated":upd,"note":note,
                   "contam": not d.get("no_contam", False),"covered":covered,"items":items})
    total += len(items); print(f"{name}: {len(items)}品")
js = "// 自動生成: tools/build.py — 各チェーン公式アレルゲン情報（2026-12-02取得）\n"
js += "window.ALLERGENS = " + json.dumps(ALL, ensure_ascii=False) + ";\n"
js += "window.CHAINS = " + json.dumps(chains, ensure_ascii=False, separators=(",",":")) + ";\n"
open(DEST, "w", encoding="utf-8").write(js)
print("total", total, "bytes", len(js.encode()))
