# 外食アレルギーさがし

今いる場所や選んだ市区町村の中で、「卵なしで食べられるメニューがあるお店」を探すスマホ向けWebアプリ。

## 仕組み
- `data.js` … 各チェーンの**公式アレルゲン情報**（28品目）を共通形式にまとめたもの
- `stores.js` … 対象チェーンの全国店舗の位置（OpenStreetMap）
- 現在地での検索は端末内で計算します（位置情報は外部に送りません）
- 市区町村での検索は、その範囲だけ Nominatim（OpenStreetMap の地名検索）に問い合わせます
- 家族のアレルゲン登録はブラウザ内（localStorage）だけに保存

## 対応チェーン（2026-12-03 時点 35チェーン）
一覧・品数・情報元は `tools/build.py` の META と、アプリの「チェーン」タブを参照。

| ジャンル | チェーン |
|---|---|
| ファミレス | サイゼリヤ、ガスト、ジョナサン、バーミヤン、夢庵、ステーキガスト、グラッチェガーデンズ、藍屋、ジョイフル |
| ファストフード | マクドナルド、モスバーガー、ゼッテリア |
| 回転寿司 | スシロー、くら寿司、はま寿司、魚屋路、かっぱ寿司 |
| 丼・定食 | すき家、吉野家、松屋、松のや、なか卯、天丼てんや、かつ庵、から好し、とんから亭、CoCo壱番屋 |
| 麺・中華 | リンガーハット、日高屋、幸楽苑 |
| 焼肉・しゃぶしゃぶ | しゃぶ葉、熟成焼肉いちばん |
| カフェ | スターバックス、むさしの森珈琲、コメダ珈琲店 |

注意が必要なもの
- すかいらーく系（ガスト等）… 公開が特定原材料9品目のみ。残りは「情報なし」表示
- ジョイフル・松屋・松のや … 旧来の一覧でマカダミアナッツが未掲載
- CoCo壱番屋 … 表に記号の説明が無いため ○◎●▲・「不明」をすべて「含む」として扱う（安全側）

未対応：ココス・丸亀製麺（自動取得を拒否）、ケンタッキー・餃子の王将（画像のみでOCRが必要）

## 記号の扱い
- 「含む」… 原材料に使用（マクドナルドの揚げ油の原材料もここに含める）
- 「混入の可能性」… 調理器具・揚げ油・工場ラインの共有など。画面のチェックで除外できる
- サイゼリヤ・すかいらーく系・スターバックス・日高屋・かっぱ寿司・CoCo壱番屋などは混入の可能性を公開していない

## データの更新手順
1. 各チェーンの公式PDF／ページを取得（URLは `tools/build.py` の META を参照）
2. `python tools/pdf_extract.py <chain> <pdf> out/<chain>.json`（mos / sushiro / kura / hama / sukiya / yoshinoya）
   （ほかに zetteria / nakau / katsuan / ichiban / tenya / joyfull も同じスクリプト）
3. 残りを変換
   - `mcd_extract.py`、`saize_extract.py`、`sbux_extract.py`
   - `skylark_extract.py <ブランドコード> <id> out/<id>.json`（コードは META の URL 末尾）
   - `html_extract.py matsuya|ringer|hidakaya <URL> out/<id>.json`（松のやは matsuya 形式）
   - `pdf2_extract.py cocoichi|kappa|kourakuen <pdf> out/<id>.json`
   - `komeda_extract.py out/komeda.json`
4. `python tools/build.py out data.js` で `data.js` を作成
5. `python tools/stores_fetch.py data.js stores.js` で店舗位置を更新（混雑で失敗したら時間をおいて再実行。`--cached` で前回取得分を再利用）
6. `sw.js` の `CACHE` の名前を変えて、スマホ側のキャッシュを更新させる

各チェーンのメニューは頻繁に変わるため、月1回程度の更新が目安。

## 注意
アプリの表示はあくまで目安。注文前に必ず店舗で確認すること。
