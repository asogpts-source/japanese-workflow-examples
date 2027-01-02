# 業務データの「合っている」を4つの小さな例で試す

1桁だけ読み違えた請求額。候補には入っていたのに引用されなかった承認済みの見積書。どちらも、何を正解と数えるかで評価が変わります。

このリポジトリでは架空のデータを使い、Pythonで失敗の原因を切り分けます。外部API、追加パッケージ、実際の請求書は不要です。

*Four runnable Python examples covering OCR, ambiguous UI selectors, RAG citation checks and invoice reconciliation. Standard library only.*

## どの例から試すか

| 確かめたいこと | 試す例 | 変えてみる入力 |
|---|---|---|
| 請求金額の誤読が残っていないか | [OCRの金額照合](#amount) | 末尾の数字を1桁変える |
| 同名ボタンを押してよいか | [画面操作の保留](#selector) | 同じ行IDを2件に増やす |
| 検索で見つけた最新版を正しく使えたか | [見積書の根拠選択](#citation) | 引用先だけを旧版に替える |
| 発注と請求のどの行に差があるか | [数量と単位の確認](#quantity) | 片方の数量を0にして、行ごと消した結果と比べる |

## 実行方法

Python 3.10以上で、[examples.py](examples.py) と [test_examples.py](test_examples.py) を同じフォルダに置いて実行します。

```sh
python examples.py
python -m unittest -v
```

```text
OCR (0.9, False)
UI hold
RAG (True, False)
CSV [('B', 20, 18)]
```

<a id="amount"></a>\n\n## 1. OCRで9割の文字が合っていたら、金額も正しい？

正解が `1234567890`、読取結果が `1234567898` なら、同じ位置の数字が一致するのは10桁中9桁です。金額として完全一致したのは1件中0件です。文字の位置ごとの一致率と金額単位の完全一致を分けると、この違いが見えます。

桁区切りを外した半角数字だけを入力します。途中に1文字挿入すると後続の位置がずれるため、編集距離を使う文字誤り率とは異なります。

<a id="selector"></a>\n\n## 2. RPAで「確認」が2個あるとき、先頭を選んでよい？

対象行のIDを手掛かりにする例です。`choose_row(["R1", "R1"], "R1")` は保留、2件目を `R2` に替えると選択です。対象が見つからない場合も保留します。これは判断ロジックを試す教材で、実際の画面は操作しません。

<a id="citation"></a>\n\n## 3. RAGの検索と引用を別々に採点する

検索候補が旧版と現行版の2件で、引用が旧版なら結果は `(True, False)` です。検索では正解が取れていても、根拠選択で誤っています。検索候補から現行版を外すと `(False, False)` になります。正解IDを事前に決められる単一根拠の例です。

<a id="quantity"></a>\n\n## 4. CSVを突き合わせる前に、重複を調べる

発注がAを10個、Bを20個、請求がBを18個、Aを10個。行順を無視して商品コードで照合すると、Bの差だけが残ります。片側にしかない明細は欠けた側を `None` とし、数量ゼロと区別します。

試しに請求へBをもう1行加えてみてください。辞書化で1行が消えるのを防ぐため、変換前に例外を出します。分納や複数単位の場合は、どの明細をまとめてよいか先に決めてください。この関数はCSVから取り出した同一単位の数量を扱います。単位が空欄なら照合を保留し、「本」と「個」のように表記が異なる場合は原票を確認してください。

### 本数が同じでも請求額が変わる例

1本3.45kgの鋼材を3本、1kgあたり200円で購入する架空の例です。1本ごとに整数kgへ四捨五入すると3kg × 3本で1,800円。合計10.35kgを四捨五入すると10kgで2,000円。重量を丸めなければ2,070円です。本数の照合に加えて、どの段階で端数を処理する契約かも確認します。

[ブラウザで3通りの金額を比較する](https://chohyo-lab-ocr.fabulousbard5.chatgpt.site/tools/steel?utm_source=github&utm_medium=referral&utm_campaign=steel)。入力値は端末内で計算し、結果をCSVで保存できます。

## 関連する日本語の教材

しごと道具研究所が公開する無料例です。以下の案内ページには、運営者が販売する関連商品の紹介もあります。このリポジトリの実行に購入は必要ありません。

[請求書OCRの無料見本](https://chohyo-lab-ocr.fabulousbard5.chatgpt.site/?utm_source=github&utm_medium=referral&utm_campaign=examples#sample) ・ [UIの判断例](https://chohyo-lab-ocr.fabulousbard5.chatgpt.site/tools/ui-check?utm_source=github&utm_medium=referral&utm_campaign=examples) ・ [購買文書の例題](https://chohyo-lab-ocr.fabulousbard5.chatgpt.site/tools/evidence?utm_source=github&utm_medium=referral&utm_campaign=examples) ・ [発注と請求の照合例](https://chohyo-lab-ocr.fabulousbard5.chatgpt.site/tools/order-match?utm_source=github&utm_medium=referral&utm_campaign=examples)
