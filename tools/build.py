"""out/*.json をまとめてアプリ用 data.js を作る"""
import sys, json, os, re, html
sys.stdout.reconfigure(encoding="utf-8")
OUT, DEST = sys.argv[1], sys.argv[2]
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","アーモンド","あわび","いか","いくら","オレンジ","カシューナッツ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]
SKY = "https://allergy.skylark.co.jp/scene_irregular?brand="
SKYNOTE = "店内メニュー。公開は特定原材料9品目のみ（混入の可能性は非公開）。選択ソース・ドレッシング等は別記載"
META = [
 # id, 表示名, ジャンル, OSM brand:ja（店名の先頭一致にも使う。別名は | 区切り）, 公式URL, 元データ更新日, 注記
 ("saizeriya","サイゼリヤ","ファミレス","サイゼリヤ","https://allergy.saizeriya.co.jp/","2026-11-23","原材料のみ掲載（調理器具は共用）"),
 ("gusto","ガスト","ファミレス","ガスト",SKY+"010016","2026-12-03取得",SKYNOTE),
 ("jonathan","ジョナサン","ファミレス","ジョナサン",SKY+"020001","2026-12-03取得",SKYNOTE),
 ("bamiyan","バーミヤン","ファミレス","バーミヤン",SKY+"170001","2026-12-03取得",SKYNOTE),
 ("yumean","夢庵","ファミレス","夢庵",SKY+"130002","2026-12-03取得",SKYNOTE),
 ("steakgusto","ステーキガスト","ファミレス","ステーキガスト",SKY+"010042","2026-12-03取得",SKYNOTE),
 ("grazie","グラッチェガーデンズ","ファミレス","グラッチェガーデンズ",SKY+"010035","2026-12-03取得",SKYNOTE),
 ("aiya","藍屋","ファミレス","藍屋",SKY+"130001","2026-12-03取得",SKYNOTE),
 ("joyfull","ジョイフル","ファミレス","ジョイフル","https://www.joyfull.co.jp/cal_pdf/cal.pdf","2026-12-01","原材料のみ掲載。マカダミアナッツは未掲載"),
 ("mcd","マクドナルド","ファストフード","マクドナルド","https://www.mcdonalds.co.jp/quality/allergy_Nutrition/allergy/","2026-12-02取得","揚げ油の原材料も「含む」として扱っています"),
 ("mos","モスバーガー","ファストフード","モスバーガー","https://www.mos.jp/menu/pdf/allergy.pdf","2026-11-11",""),
 ("zetteria","ゼッテリア","ファストフード","ゼッテリア","https://images.zensho.co.jp/materials/zetteria/allergen/allergen.pdf","2026-12-02",""),
 ("sushiro","スシロー","回転寿司","スシロー","https://www.akindo-sushiro.co.jp/menu/allergy.html","2026-11-27",""),
 ("kura","くら寿司","回転寿司","くら寿司","https://www.kurasushi.co.jp/common/pdf/kura_allergen.pdf","2026-12-02取得","アーモンド・マカダミアナッツは未掲載"),
 ("hama","はま寿司","回転寿司","はま寿司","https://www.hama-sushi.co.jp/menu/allergen/","2026-12-01",""),
 ("totoyamichi","魚屋路","回転寿司","魚屋路",SKY+"010006","2026-12-03取得",SKYNOTE),
 ("kappa","かっぱ寿司","回転寿司","かっぱ寿司","https://www.kappasushi.jp/master_data/pdf/info_allergen.pdf","2026-11-17","原材料のみ掲載。選ぶソース・卓上調味料は含まず。表が崩れていた数品目は未収録"),
 ("sukiya","すき家","丼・定食","すき家","https://images.zensho.co.jp/materials/sukiya/allergen/allergen.pdf","2026-11-25",""),
 ("yoshinoya","吉野家","丼・定食","吉野家","https://www.yoshinoya.com/pdf/allergy/","2026-11-26",""),
 ("matsuya","松屋","丼・定食","松屋","https://www.matsuyafoods.co.jp/matsuya/safety/allergen.html","2026-12-01","マカダミアナッツは未掲載"),
 ("matsunoya","松のや","丼・定食","松のや","https://www.matsuyafoods.co.jp/matsunoya/safety/allergen.html","2026-12-03取得","マカダミアナッツは未掲載"),
 ("nakau","なか卯","丼・定食","なか卯","https://images.zensho.co.jp/materials/nakau/allergen/allergen.pdf","2026-12-02",""),
 ("tenya","天丼てんや","丼・定食","天丼てんや|てんや","https://www.tenya.co.jp/pdf/allergen-shop.pdf","2026-11-12","原材料のみ掲載（揚げ油・調理器具は共用）"),
 ("katsuan","かつ庵","丼・定食","かつ庵","https://images.zensho.co.jp/materials/katsuan/allergen/allergen.pdf","2026-12-03",""),
 ("karayoshi","から好し","丼・定食","から好し",SKY+"010221","2026-12-03取得",SKYNOTE),
 ("tonkaratei","とんから亭","丼・定食","とんから亭",SKY+"010217","2026-12-03取得",SKYNOTE),
 ("cocoichi","CoCo壱番屋","丼・定食","CoCo壱番屋|ココイチ","https://www.ichibanya.co.jp/menu/pdf/allergy.pdf","2026-12-01","表に記号の説明が無いため ○◎●▲・「不明」はすべて「含む」として扱っています（揚げ油は共用）"),
 ("ringer","リンガーハット","麺・中華","リンガーハット","https://www.ringerhut.jp/quality/allergy-nutrition_value/","2026-11-16",""),
 ("hidakaya","日高屋","麺・中華","日高屋|熱烈中華食堂日高屋","https://hidakaya.hiday.co.jp/hits/ja/menu/allergy.html","2026-12-03取得","原材料のみ掲載"),
 ("kourakuen","幸楽苑","麺・中華","幸楽苑","https://www.kourakuen.co.jp/upload/pdf/allergy.pdf","2026-12-03取得",""),
 ("shabuyo","しゃぶ葉","焼肉・しゃぶしゃぶ","しゃぶ葉",SKY+"190010","2026-12-03取得",SKYNOTE),
 ("ichiban","熟成焼肉いちばん","焼肉・しゃぶしゃぶ","熟成焼肉いちばん","https://images.zensho.co.jp/materials/jukusei-ichiban/allergen/allergen.pdf","2026-12-01",""),
 ("starbucks","スターバックス","カフェ","スターバックス","https://product.starbucks.co.jp/allergy/allergen/","2026-12-02","ドリンクは標準のミルクでの情報。カスタマイズで変わります"),
 ("musashino","むさしの森珈琲","カフェ","むさしの森珈琲",SKY+"190011","2026-12-03取得",SKYNOTE),
 ("komeda","コメダ珈琲店","カフェ","コメダ珈琲店|コメダ珈琲","https://www.komeda.co.jp/allergy_check/","2026-12-03取得","混入の可能性は各メニューの注記から読み取り"),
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
