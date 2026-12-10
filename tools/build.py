"""out/*.json をまとめてアプリ用 data.js を作る"""
import sys, json, os, re, html
sys.stdout.reconfigure(encoding="utf-8")
OUT, DEST = sys.argv[1], sys.argv[2]
ALL = ["卵","乳","小麦","えび","かに","そば","落花生","くるみ","カシューナッツ","アーモンド","あわび","いか","いくら","オレンジ","キウイフルーツ","牛肉","ごま","さけ","さば","大豆","鶏肉","バナナ","ピスタチオ","豚肉","マカダミアナッツ","もも","やまいも","りんご","ゼラチン"]   # 2026年4月改正：義務9品目（カシューナッツ追加）＋推奨20品目（ピスタチオ追加）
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
 ("royalhost","ロイヤルホスト","ファミレス","ロイヤルホスト","https://www.royalhost.jp/safety/product_infomation.html","2026-11-25","標準店の一覧（空港・限定店は別表）。店内の調理器具・食器・揚げ油は共用。ピスタチオが「調査中」の料理は含む扱い"),
 ("dennys","デニーズ","ファミレス","デニーズ","https://www.dennys.jp/safety/allergy/","2026-11-01","通常店の店内メニュー（新宿西口・赤坂駅前は別表）。原材料のみ掲載。調理器具・揚げ油は共用"),
 ("bigboy","ビッグボーイ","ファミレス","ビッグボーイ","https://www.bigboyjapan.co.jp/allergen/menu/list/","2026-11-24","ソースを選ぶメニューはソースごとに掲載（早稲田店・ステーキビッグボーイは別表）"),
 ("jolly","ジョリーパスタ","ファミレス","ジョリーパスタ","https://images.zensho.co.jp/materials/jolly-pasta/allergen/allergen.pdf","2026-12-01","調理器具・揚げ油は共用。パスタは共通の釜でゆでる（フェットチーネは卵を含む）。好みで使う調味料は含まず"),
 ("stm_kamakura","鎌倉パスタ","ファミレス","鎌倉パスタ|生麺専門鎌倉パスタ","https://www.saint-marc-hd.jp/allergy_check/","2026-12-04取得","混入の可能性は非公開（共通の設備で調理するものあり）"),
 ("stm_saintmarc","サンマルク","ファミレス","サンマルク","https://www.saint-marc-hd.jp/allergy_check/","2026-12-04取得","混入の可能性は非公開（共通の設備で調理するものあり）"),
 ("sato","和食さと","ファミレス","和食さと","https://www.sato-res.com/pages/sato-allergy","2026-12-03","公開は改正前の特定原材料8品目のみ（カシューナッツは情報なし）。卓上調味料は含まず（醤油に小麦）。麺は共通の釜でゆでる"),
 ("mcd","マクドナルド","ファストフード","マクドナルド","https://www.mcdonalds.co.jp/quality/allergy_Nutrition/allergy/","2026-12-02取得","揚げ油の原材料も「含む」として扱っています"),
 ("mos","モスバーガー","ファストフード","モスバーガー","https://www.mos.jp/menu/pdf/allergy.pdf","2026-11-11",""),
 ("zetteria","ゼッテリア","ファストフード","ゼッテリア","https://images.zensho.co.jp/materials/zetteria/allergen/allergen.pdf","2026-12-02",""),
 ("freshness","フレッシュネスバーガー","ファストフード","フレッシュネスバーガー","https://www.freshnessburger.co.jp/pdf/allergy.pdf","2026-08-10","原材料のみ掲載（調理器具・揚げ油は共用）"),
 ("dominos","ドミノ・ピザ","ファストフード","ドミノ・ピザ|ドミノピザ","https://www.dominos.jp/allergen-pizzas-information","2026-12-03取得","ピザは生地ごとに掲載。工場（▲）・店舗調理（▽）での混入の可能性も表示"),
 ("subway","サブウェイ","ファストフード","サブウェイ|SUBWAY|Subway","https://subway.co.jp/menu/allergy/","2026-11-26","標準のパン・ソースでの情報（具材ごとの和集合）。パンやソースを変えると変わります"),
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
 ("pepper","ペッパーランチ","丼・定食","ペッパーランチ","https://pepperlunch.com/allergysheet.pdf","2026-12-03取得","マカダミアナッツは未掲載"),
 ("shiroku","おひつごはん四六時中","丼・定食","おひつごはん四六時中|四六時中","https://www.aeoneaheart.co.jp/special/foodcourtallergy/","2026-11-20","イオンのフードコート店。全料理を同じ調理器具・揚げ油・ゆで麺機で調理。おひつは白だし・薬味・たれを含まない（別項目）"),
 ("katsuya","かつや","丼・定食","かつや|とんかつ かつや","https://www.arclandservice.co.jp/katsuya/menu/","2026-11-24","△は工場の製造ライン共有、☆は店舗での調理器具共有（どちらも混入の可能性として表示）"),
 ("ringer","リンガーハット","麺・中華","リンガーハット","https://www.ringerhut.jp/quality/allergy-nutrition_value/","2026-11-16",""),
 ("hanamaru","はなまるうどん","麺・中華","はなまるうどん|はなまる","https://www.hanamaruudon.com/menu/","2026-12-09","△はうどんの調理工程での卵の付着（混入の可能性として表示）。天ぷら等は店舗で揚げ油を共用、おでんは同じ鍋。記号欄が読み取れなかった数品は除外"),
 ("hidakaya","日高屋","麺・中華","日高屋|熱烈中華食堂日高屋","https://hidakaya.hiday.co.jp/hits/ja/menu/allergy.html","2026-12-03取得","原材料のみ掲載"),
 ("kourakuen","幸楽苑","麺・中華","幸楽苑","https://www.kourakuen.co.jp/upload/pdf/allergy.pdf","2026-12-03取得",""),
 ("osakaohsho","大阪王将","麺・中華","大阪王将","https://www.osaka-ohsho.com/menu/pdf/allergen.pdf","2026-12-03取得","原材料のみ掲載"),
 ("rairaitei","来来亭","麺・中華","来来亭","https://www.rairaitei.co.jp/allergy/","2026-12-03取得","調理段階で共有するものも「含む」として表示（店舗の共通設備で扱う：卵・乳・牛肉・ごま・さば・バナナ・りんご・豚肉・ゼラチン）"),
 ("yamaokaya","山岡家","麺・中華","ラーメン山岡家|山岡家","https://www.yamaokaya.com/data/allergies.pdf","2026-12-04取得","公開は16品目のみ（あわび・いか・いくら・牛肉などは未掲載）。調理器具・食器は共用"),
 ("kagetsu","らあめん花月嵐","麺・中華","らあめん花月嵐|花月嵐","https://www.kagetsu.co.jp/menu/allergen","2026-12-02","混入の可能性は非公開（麺工場でそばを使用）。旧品目表でマカダミアナッツは未掲載"),
 ("shabuyo","しゃぶ葉","焼肉・ステーキ・しゃぶしゃぶ","しゃぶ葉",SKY+"190010","2026-12-03取得",SKYNOTE),
 ("ichiban","熟成焼肉いちばん","焼肉・ステーキ・しゃぶしゃぶ","熟成焼肉いちばん","https://images.zensho.co.jp/materials/jukusei-ichiban/allergen/allergen.pdf","2026-12-01",""),
 ("yakinikuking","焼肉きんぐ","焼肉・ステーキ・しゃぶしゃぶ","焼肉きんぐ","https://www.yakiniku-king.jp/allergy/yakiniku-king-allergy.pdf","2026-11-11","公開は改正前の特定原材料8品目のみ（カシューナッツは情報なし。混入の可能性は非公開）"),
 ("gyukaku","牛角","焼肉・ステーキ・しゃぶしゃぶ","牛角","https://www.gyukaku.ne.jp/allergy/","2026-11-27","原材料のみ掲載（北海道・大分・熊本は別表）"),
 ("kuidon","くいどん","焼肉・ステーキ・しゃぶしゃぶ","くいどん","https://kuidon.kisoji.co.jp/allergen.html","2026-07-21","原材料のみ掲載"),
 ("kisoji","木曽路","焼肉・ステーキ・しゃぶしゃぶ","木曽路","https://shabu-shabu.kisoji.co.jp/allergy.html","2026-12-04取得","原材料のみ掲載。香の物・アイス・先付は含まず"),
 ("ikinari","いきなり!ステーキ","焼肉・ステーキ・しゃぶしゃぶ","いきなり!ステーキ|いきなりステーキ|いきなり！ステーキ","https://ikinaristeak.com/wp-content/uploads/allergyinfo.pdf","2026-10-23","ステーキソース・ドレッシングは別項目"),
 ("steakdon","ステーキのどん","焼肉・ステーキ・しゃぶしゃぶ","ステーキのどん","https://www.steak-don.jp/menu_allergen.html","2026-11-05","アーモンド・マカダミアナッツは未掲載。選べるソース・卓上ソースは別項目"),
 ("torikizoku","鳥貴族","居酒屋","鳥貴族","https://torikizoku.co.jp/allergy/","2026-12-04取得","全メニューを同じ厨房で調理（混入の可能性あり）。旧品目表でマカダミアナッツは未掲載"),
 ("kushitanaka","串カツ田中","居酒屋","串カツ田中","https://www.kushi-tanaka.com/img/files/up/allergen/kushikatsu.pdf","2026-09-17","全メニューを同じ厨房で調理"),
 ("starbucks","スターバックス","カフェ・スイーツ","スターバックス","https://product.starbucks.co.jp/allergy/allergen/","2026-12-02","ドリンクは標準のミルクでの情報。カスタマイズで変わります"),
 ("musashino","むさしの森珈琲","カフェ・スイーツ","むさしの森珈琲",SKY+"190011","2026-12-03取得",SKYNOTE),
 ("komeda","コメダ珈琲店","カフェ・スイーツ","コメダ珈琲店|コメダ珈琲","https://www.komeda.co.jp/allergy_check/","2026-12-03取得","混入の可能性は各メニューの注記から読み取り"),
 ("doutor","ドトールコーヒー","カフェ・スイーツ","ドトールコーヒーショップ|ドトールコーヒー","https://allergy.doutor.co.jp/allergy_check/doutor_coffee_shop","2026-12-03取得","混入の可能性は非公開"),
 ("excelsior","エクセルシオール カフェ","カフェ・スイーツ","エクセルシオール カフェ|エクセルシオールカフェ|エクセルシオール","https://allergy.doutor.co.jp/allergy_check/excelsior_caffe","2026-12-03取得","混入の可能性は非公開"),
 ("tullys","タリーズコーヒー","カフェ・スイーツ","タリーズコーヒー|タリーズ","https://www.tullys.co.jp/menu/allergy/","2026-12-01","ドリンクはミルクの種類ごと。混入の可能性は非公開"),
 ("pronto","プロント","カフェ・スイーツ","プロント|PRONTO","https://www.pronto.co.jp/commitment.html","2026-12-01","カフェタイムのメニュー。原材料のみ掲載"),
 ("takakura","高倉町珈琲","カフェ・スイーツ","高倉町珈琲","https://www.takakuramachi-coffee.co.jp/menu/allergen/","2026-12-03","原材料のみ掲載"),
 ("misdo","ミスタードーナツ","カフェ・スイーツ","ミスタードーナツ","https://www.misterdonut.jp/m_menu/eiyou/allergy.pdf","2026-12-03取得","原材料のみ掲載（ショップ・工場で製造工程を共有）"),
 ("krispy","クリスピー・クリーム・ドーナツ","カフェ・スイーツ","クリスピー・クリーム・ドーナツ|クリスピークリームドーナツ|Krispy Kreme","https://krispykreme.jp/cms/wp-content/uploads/allergie.pdf","2026-12-04取得","全ドーナツの製造エリア・店舗の設備は共通"),
 ("stm_cafe","サンマルクカフェ","カフェ・スイーツ","サンマルクカフェ","https://www.saint-marc-hd.jp/allergy_check/","2026-12-04取得","混入の可能性は非公開（共通の設備で調理するものあり）"),
 ("stm_kurashiki","倉式珈琲店","カフェ・スイーツ","倉式珈琲店","https://www.saint-marc-hd.jp/allergy_check/","2026-12-04取得","混入の可能性は非公開（共通の設備で調理するものあり）"),
 ("gongcha","ゴンチャ","カフェ・スイーツ","ゴンチャ|Gong cha|貢茶","https://www.gongcha.co.jp/wp-content/themes/gongcha/pdf/gongcha_Allergy_Energy_and_Caffeine.pdf","2026-11-26","混入の可能性は非公開"),
 ("31ice","サーティワン アイスクリーム","カフェ・スイーツ","サーティワン アイスクリーム|サーティワンアイスクリーム|サーティワン|バスキン・ロビンス|Baskin-Robbins","https://www.31ice.co.jp/contents/calorieallergy/","2026-12-04取得","アレルギーのある人には混入を避けるためカップ（とアイスクリームケーキ）のみの販売。そば・えび・かに・あわび・いか・いくら・牛肉・さけ・さば・鶏肉・豚肉・やまいもは店で使っていない"),
 ("dipperdan","ディッパーダン","カフェ・スイーツ","ディッパーダン|DIPPER DAN","https://dipperdan.jp/allergen/","2026-10-15","混入の可能性は非公開"),
 ("beardpapa","ビアードパパ","カフェ・スイーツ","ビアードパパ|ビアードパパの作りたて工房|beard papa","https://www.beardpapa.jp/","2026-10-29","混入の可能性は非公開（小麦・卵・乳など13品目を使う設備で製造）。※付きは一部店舗限定"),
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
        # c: 含む(29品目のindex)、x: 混入の可能性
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
