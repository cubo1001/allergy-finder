# 外食アレルギーさがし

今いる場所や選んだ市区町村の中で、「卵なしで食べられるメニューがあるお店」を探すスマホ向けWebアプリ。

## 仕組み
- `data.js` … 各チェーンの**公式アレルゲン情報**（28品目）を共通形式にまとめたもの
- `stores.js` … 対象チェーンの全国店舗の位置（OpenStreetMap）
- 現在地での検索は端末内で計算します（位置情報は外部に送りません）
- 市区町村での検索は、その範囲だけ Nominatim（OpenStreetMap の地名検索）に問い合わせます
- 家族のアレルゲン登録はブラウザ内（localStorage）だけに保存

## 対応チェーン（2026-12-09 時点 74チェーン）
一覧・品数・情報元は `tools/build.py` の META と、アプリの「チェーン」タブを参照。

| ジャンル | チェーン |
|---|---|
| ファミレス | サイゼリヤ、ガスト、ジョナサン、バーミヤン、夢庵、ステーキガスト、グラッチェガーデンズ、藍屋、ジョイフル、ロイヤルホスト、デニーズ、ビッグボーイ、ジョリーパスタ、和食さと、鎌倉パスタ、サンマルク |
| ファストフード | マクドナルド、モスバーガー、ゼッテリア、フレッシュネスバーガー、ドミノ・ピザ、サブウェイ |
| 回転寿司 | スシロー、くら寿司、はま寿司、魚屋路、かっぱ寿司 |
| 丼・定食 | すき家、吉野家、松屋、松のや、なか卯、天丼てんや、かつ庵、から好し、とんから亭、CoCo壱番屋、ペッパーランチ、おひつごはん四六時中、かつや |
| 麺・中華 | はなまるうどん、リンガーハット、日高屋、幸楽苑、大阪王将、来来亭、山岡家、らあめん花月嵐 |
| 焼肉・ステーキ・しゃぶしゃぶ | しゃぶ葉、熟成焼肉いちばん、焼肉きんぐ、牛角、くいどん、木曽路、いきなり!ステーキ、ステーキのどん |
| 居酒屋 | 鳥貴族、串カツ田中 |
| カフェ・スイーツ | スターバックス、むさしの森珈琲、コメダ珈琲店、ドトールコーヒー、エクセルシオール カフェ、タリーズコーヒー、プロント、高倉町珈琲、ミスタードーナツ、クリスピー・クリーム・ドーナツ、サンマルクカフェ、倉式珈琲店、ゴンチャ、サーティワン アイスクリーム、ディッパーダン、ビアードパパ |

注意が必要なもの
- すかいらーく系（ガスト等）… 公開が特定原材料9品目のみ。残りは「情報なし」表示
- ジョイフル・松屋・松のや … 旧来の一覧でマカダミアナッツが未掲載
- 焼肉きんぐ・和食さと … 特定原材料8品目のみ公開
- 山岡家 … 公開は16品目のみ（残りは「情報なし」表示）
- おひつごはん四六時中（イオンのフードコート）… 全料理を同じ調理器具・揚げ油・ゆで麺機で調理
- かつや … 空欄（記号の抜け）は「含む」として扱う
- サーティワン … カップでの情報（コーンは別途含有あり）
- 鳥貴族 … 全メニューを同じ厨房で調理（品目ごとの混入表示はなし）
- サブウェイ … 標準のパン・ソースでの情報（具材ごとの表を商品ごとに合算）
- CoCo壱番屋 … 表に記号の説明が無いため ○◎●▲・「不明」をすべて「含む」として扱う（安全側）
- はなまるうどん … △（うどんの調理工程での卵の付着）は混入扱い。PDFで記号欄が読み取れなかった数品は除外
- ビアードパパ … 混入の可能性は非公開。※付きは一部店舗限定
- 来来亭 … 調理段階で共有するアレルゲンも「含む」として公式に表示されている

未対応：ココス・丸亀製麺・安楽亭（自動取得を拒否）、ケンタッキー（画像PDF）・餃子の王将・天下一品（画像のみでOCRが必要）、ウェンディーズ・ファーストキッチン（表の列が結合されていて読み取り不可）、ゆで太郎・富士そば・やよい軒・大戸屋・とんかつさぼてん・カプリチョーザ・ピエトロ・魁力屋・ほっともっと・一風堂（一覧表が見つからない）

## ショッピングモール検索
「モールで」を選ぶと、現在地を含むショッピングモール（なければ3km以内の候補）を判定し、その中の対応チェーンの店を「フードコート」「レストラン・カフェなど」に分けて表示する。モール名での検索も可。
- モールの外形・フードコートの範囲は OpenStreetMap の shop=mall / department_store / amenity=food_court（malls.js）
- モール内の店＝外形の中（＋25m）にある店、または店名にモール名を含み500m以内の店
- フードコート＝フードコートの範囲内にある店、または店名に「フードコート」を含む店（それ以外もフードコート内の場合あり）
- **イオンモール・ららぽーと（約150館）は公式サイトの飲食店一覧**を使う（malls.js の TENANTS）。全飲食店をフードコート／レストランに分けて表示し、対応チェーンはメニュー判定、それ以外は「アレルゲン情報なし」。キッズメニューの有無も表示（イオンモールのみ）
  - 取得：`mall_tenants.py <aeon_malls.json> <out.json>`（公開ページのみ。イオンモールのAPIは自動取得を拒否するため使わない）→ `tenants_build.py <out.json> data.js malls.js`
  - www.aeon.jp/sc/ 系のモールはフードコートの区別なし。イオンモール熊本・宇城・四日市北・須坂・仙台上杉・mozo・THE OUTLETS 各館は未取得
- **アリオ（18館）・イオンタウン（56館）・ゆめタウン／ゆめモール（58館）も公式サイトの飲食店一覧**を使う：`mall_tenants.py --extra <out.json>` で取得し、上の一覧と結合して `tenants_build.py` に渡す
  - アリオはフードコートの区別あり。イオンタウン・ゆめタウンは区別なし（「飲食店」としてまとめて表示）
  - イオンタウンは公式サイトが一部のページの自動取得を拒否する（403）ため、取得できた館のみ（回避はしない）

## 記号の扱い
- 「含む」… 原材料に使用（マクドナルドの揚げ油の原材料もここに含める）
- 「混入の可能性」… 調理器具・揚げ油・工場ラインの共有など。画面のチェックで除外できる
- サイゼリヤ・すかいらーく系・スターバックス・日高屋・かっぱ寿司・CoCo壱番屋などは混入の可能性を公開していない

## データの更新手順
1. 各チェーンの公式PDF／ページを取得（URLは `tools/build.py` の META を参照）
2. `python tools/pdf_extract.py <chain> <pdf> out/<chain>.json`（mos / sushiro / kura / hama / sukiya / yoshinoya）
   （ほかに zetteria / nakau / katsuan / ichiban / tenya / joyfull / misdo / takakura / yakinikuking / kuidon / dennys / subway / pronto も同じスクリプト。pronto は3つのPDFを + でつなぐ）
3. 残りを変換
   - `mcd_extract.py`、`saize_extract.py`、`sbux_extract.py`
   - `skylark_extract.py <ブランドコード> <id> out/<id>.json`（コードは META の URL 末尾）
   - `html_extract.py matsuya|ringer|hidakaya|rairaitei <URL> out/<id>.json`（松のやは matsuya 形式）
   - `pdf2_extract.py cocoichi|kappa|kourakuen <pdf> out/<id>.json`
   - `komeda_extract.py out/komeda.json`、`tullys_extract.py out/tullys.json`、`bigboy_extract.py out/bigboy.json`
   - `doutor_extract.py doutor_coffee_shop|excelsior_caffe <id> out/<id>.json`
   - `pdf2_extract.py freshness|gyukaku|royalhost|pepper|osakaohsho …`（freshness・gyukaku は kappa と同じ形式）
   - `html_extract.py dominos "<ピザURL>+<サイドURL>" out/dominos.json`
   - `pdf2_extract.py ikinari|steakdon|stm_cafe|stm_kamakura|stm_kurashiki|stm_saintmarc …`（steakdon は5つのPDFを + でつなぐ）、`torikizoku_extract.py out/torikizoku.json`
   - `pdf_extract.py` の CONF: `cat_none` は記号欄が結合セルの行だけを分類見出しにする（空欄の行はアレルゲンなしの商品として残す）
   - モール：`malls_build.py <overpass_geom.json> stores.js malls.js`（クエリはファイル冒頭に記載）
   - Overpass が混雑して全件取得に失敗するときは `stores_add.py data.js stores.js <id> …` で新チェーン分だけ既存の stores.js に追加できる
4. `python tools/build.py out data.js` で `data.js` を作成
5. `python tools/stores_fetch.py data.js stores.js` で店舗位置を更新（混雑で失敗したら時間をおいて再実行。`--cached` で前回取得分を再利用）
6. `sw.js` の `CACHE` の名前を変えて、スマホ側のキャッシュを更新させる

各チェーンのメニューは頻繁に変わるため、月1回程度の更新が目安。

## 注意
アプリの表示はあくまで目安。注文前に必ず店舗で確認すること。
