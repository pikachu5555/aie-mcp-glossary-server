# AIエンジニアリング用語集 MCP サーバー

AIエンジニアリング実践講座 2026 第6回・最終課題の成果物です。

第3回で関数ツールとして作った「用語集」を、**MCP サーバーとして切り出し**、
stdio / Streamable HTTP の両方で使えるようにしました。新しいツール
`make_quiz` の追加、引数の範囲チェック、MCP 越しのエラーの見え方の確認、
ツールの説明文（docstring）の A/B 比較までを含みます。

**LLM は使いません。全機能が API キーなしで動きます**
（比較対象は「モデルに見えている入力そのもの」である tools/list の内容です）。

## 公開しているツール（4つ）

| ツール | 内容 |
|---|---|
| `search_glossary` | 用語名・読み・定義への部分一致検索。戻り値は用語名と定義の要約のみ |
| `get_term` | 用語の詳細（定義・詳細説明・関連講義回・関連用語）。未登録の用語では登録済み一覧つきのエラー |
| `make_quiz` | 用語の定義を当てる選択式クイズを生成（新ツール）。選択肢数 3〜5 の範囲チェックつき。生成は決定的（同じ入力→同じクイズ） |
| `list_terms` | 登録済み用語の一覧 |

用語データは `data/glossary.json`（全14語。本講座のテーマに沿って自作）。

## セットアップと実行

前提: Python 3.11+

```bash
python3 -m venv .venv
.venv/bin/pip install "mcp>=1.0,<2" pytest   # pyproject.toml の依存と同じ
```

> **注意**: MCP Python SDK の 2.x では FastMCP が `MCPServer` に改名され
> API が変わっています。本プロジェクトは講座資料と同じ v1 系に固定しています。

```bash
# サーバー単体起動（stdio）
.venv/bin/python -m src.server

# サーバー単体起動（Streamable HTTP, http://127.0.0.1:8000/mcp）
.venv/bin/python -m src.server --http

# クライアントデモ（stdio: tools/list 表示 → 呼び出しトレース → エラーの見え方）
.venv/bin/python examples/client_demo.py

# クライアントデモ（HTTP: 先に --http でサーバーを起動しておく）
.venv/bin/python examples/http_client_demo.py

# docstring A/B 比較（results/docstring_ab.md を生成）
.venv/bin/python examples/eval_docstrings.py

# テスト
.venv/bin/python -m pytest -q
```

## stdio と Streamable HTTP の違い（実際に動かして確認した範囲）

| 観点 | stdio | Streamable HTTP |
|---|---|---|
| 起動 | クライアントがサーバーを**サブプロセスとして起動**する（command + args を設定に書く） | サーバーを**独立プロセスとして先に起動**しておく（uvicorn が待ち受ける） |
| ポート | 使わない（標準入出力で通信） | 127.0.0.1:8000 を開く。エンドポイントは `/mcp` |
| プロセスの寿命 | クライアントと一体（クライアントが終わればサーバーも終わる） | クライアントと独立。複数のクライアントから接続できる |
| 設定ファイルの書き方 | `{"command": ..., "args": [...]}` | `{"url": "http://127.0.0.1:8000/mcp"}` |
| 注意点 | 設定に書いたコマンドがそのまま実行される。出所の分からないサーバーを設定に書かない | ポートに到達できる範囲がそのまま利用可能範囲になる。公開範囲を意識する |
| tools/list の中身 | 同じ4ツール・同じ説明文（両方式で一致を確認） | 同上 |

HTTP クライアントでは、実行環境のプロキシ環境変数（`HTTP_PROXY` 等）が
localhost 接続に干渉して失敗するケースがあったため、
`examples/http_client_demo.py` では `trust_env=False` で環境プロキシを
明示的に無効化しています（ローカルサーバー相手ではプロキシ不要）。

## docstring の A/B 比較

`search_glossary` の説明文を2通り用意し、`DOCSTRING_VARIANT` 環境変数で
切り替えて tools/list を比べました（詳細: `results/docstring_ab.md`）。

- A（9字）: 「用語集を検索する。」— 何をするかしか伝わらない
- B（164字、既定）: 引数の渡し方（単語1つ・部分一致）、戻り値の形、
  `get_term` との使い分けまで明記

説明文はモデルへのインターフェースそのものなので、B のように
「誤用を防ぐ情報」を含める設計にしました。代わりに説明文が長くなり、
ツール全体でモデルに渡すトークン数は増える、というトレードオフも記録しています。
どちらの説明文が実際のモデルの呼び分けを良くするかは、API キーのある環境で
同じ質問セットを LLM に試す比較が必要です（本プロジェクトの範囲外）。

## エラーの見え方

サーバー側で `ValueError` を送出すると、クライアントには `isError: true` と
メッセージ本文が返ります（`results/client_demo.log` の「エラーの見え方」参照）。

- 未登録の用語 → 「用語『…』は用語集に登録されていません。登録済みの用語: …」
  と**次に使える情報（登録済み一覧）まで返す**ことで、モデルが自分で
  直して再試行できる形にしています
- 範囲外の引数 → 「num_choices は 3〜5 で指定してください（受け取った値: 9）」

## テスト

`tests/test_mcp_server.py`（5件、全通過・`results/pytest.log`）:
ツール一覧と説明文の存在、検索と詳細の正常系、クイズ生成の正常系、
未登録用語と範囲外引数で理由の分かるエラーが返ること。
LLM の代わりに MCP クライアントから直接プロトコルを叩く方式で、
API キーなしで再現できます。

## 他のクライアントから使う（発展）

`.vscode/mcp.json` を置いてあるので、VS Code の Copilot Chat
（Agent モード）からも同じサーバーを使う設定になっています
（形式は `servers`、コマンドはリポジトリのルートで実行されます）。
「サーバーを1つ作ればクライアントを選ばずに使える」ことの確認は、
Codespaces 上での手作業が要るため、本リポジトリでは設定ファイルの
用意までとし、実機確認は未実施です。

LLM エージェント（Pydantic AI 等）から使う場合は、MCP クライアントとして
このサーバーを接続するだけで、tools/list の内容がそのままモデルの
ツール定義になります。その実行には各モデルの API キーが必要です。

## 構成

```
src/server.py        MCP サーバー本体（FastMCP、stdio / --http）
src/glossary.py      検索・詳細・クイズ生成のロジック（LLM 非依存）
data/glossary.json   用語データ（14語）
examples/            クライアントデモ（stdio / HTTP）と docstring 実験
tests/               プロトコルレベルのテスト
results/             実行ログ（pytest、stdio デモ、HTTP デモ、docstring 比較）
.vscode/mcp.json     Copilot Chat 用の MCP 設定
```

## 実行結果の要約

- pytest: **5 passed**
- stdio デモ: 4ツールの tools/list、検索・詳細・クイズの呼び出し、
  エラー2種の表示まで確認（`results/client_demo.log`）
- HTTP デモ: 同じ4ツールの一覧と検索呼び出しを確認（`results/http_client.log`）
- docstring 比較: A 9字 / B 164字、観察メモつき（`results/docstring_ab.md`）
