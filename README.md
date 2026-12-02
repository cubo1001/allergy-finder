# 外食アレルギーさがし

今いる場所や選んだ市区町村の中で、「卵なしで食べられるメニューがあるお店」を探すスマホ向けWebアプリ。

## 仕組み
- `data.js` … 各チェーンの**公式アレルゲン情報**（28品目）を共通形式にまとめたもの
- `stores.js` … 対象チェーンの全国店舗の位置（OpenStreetMap）
- 現在地での検索は端末内で計算します（位置情報は外部に送りません）
- 市区町村での検索は、その範囲だけ Nominatim（OpenStreetMap の地名検索）に問い合わせます
- 家族のアレルゲン登録はブラウザ内（localStorage）だけに保存

## 対応チェーン（2026-12-02 取得）
| チェーン | 品数 | 情報元 |
|---|---|---|
| サイゼリヤ | 113 | allergy.saizeriya.co.jp（JSON） |
| ガスト | 279 | allergy.skylark.co.jp 一覧表（店内メニュー、特定原材料9品目のみ） |
| マクドナルド | 203 | mcdonalds.co.jp アレルギー一覧表（HTML） |
| モスバーガー | 133 | mos.jp アレルギーPDF |
| スシロー | 604 | akindo-sushiro.co.jp アレルギーPDF |
| くら寿司 | 364 | kurasushi.co.jp アレルゲンPDF（アーモンド・マカダミア未掲載） |
| はま寿司 | 560 | zensho アレルゲンPDF |
| すき家 | 209 | zensho アレルゲンPDF |
| 吉野家 | 140 | yoshinoya.com アレルギーPDF |
| スターバックス | 136 | product.starbucks.co.jp（JSON） |

未対応：ココス（自動取得を拒否）、ジョイフル、ケンタッキー、丸亀製麺

## 記号の扱い
- 「含む」… 原材料に使用（マクドナルドの揚げ油の原材料もここに含める）
- 「混入の可能性」… 調理器具・揚げ油・工場ラインの共有など。画面のチェックで除外できる
- サイゼリヤ・ガスト・スターバックスは混入の可能性を公開していない

## データの更新手順
1. 各チェーンの公式PDF／ページを取得（URLは `tools/build.py` の META を参照）
2. `python tools/pdf_extract.py <chain> <pdf> out/<chain>.json`（mos / sushiro / kura / hama / sukiya / yoshinoya）
3. `python tools/mcd_extract.py`、`saize_extract.py`、`sbux_extract.py`、`skylark_extract.py 010016 gusto out/gusto.json` で残りを変換
4. `python tools/build.py out data.js` で `data.js` を作成
5. `python tools/stores_fetch.py data.js stores.js` で店舗位置を更新（混雑で失敗したら時間をおいて再実行。`--cached` で前回取得分を再利用）
6. `sw.js` の `CACHE` の名前を変えて、スマホ側のキャッシュを更新させる

各チェーンのメニューは頻繁に変わるため、月1回程度の更新が目安。

## 注意
アプリの表示はあくまで目安。注文前に必ず店舗で確認すること。
