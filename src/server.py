"""AIエンジニアリング用語集 MCP サーバー。

第3回で関数として作った「用語集ツール」を、第6回の課題として
MCP サーバーに切り出したもの。stdio / Streamable HTTP の両対応。

起動:
    python -m src.server            # stdio
    python -m src.server --http     # Streamable HTTP (http://127.0.0.1:8000/mcp)

環境変数 DOCSTRING_VARIANT=A|B で search_glossary の説明文を切り替える
（説明文の書き方がモデルへの見え方をどう変えるかを比べる実験用）。
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server.fastmcp import FastMCP

from src import glossary

mcp = FastMCP("aie-glossary")

# --- search_glossary の説明文バリアント（docstring 実験用） ---
SEARCH_DESCRIPTIONS = {
    # A: 最小限の説明
    "A": "用語集を検索する。",
    # B: 使い方・引数の渡し方・他ツールとの使い分けまで書いた説明
    "B": (
        "AIエンジニアリング用語集をキーワードで検索する。"
        "引数 query には、用語名の一部、読み、または定義に含まれそうな言葉を1つ渡す"
        "（部分一致で探すので、文ではなく単語がよい）。"
        "戻り値は用語名と定義の要約の一覧で、ヒットしなければ空のリストが返る。"
        "正確な用語名が既に分かっていて詳細が欲しい場合は get_term を使うこと。"
    ),
}


def search_glossary(query: str) -> list[dict]:
    return glossary.search_glossary(query)


variant = os.environ.get("DOCSTRING_VARIANT", "B").upper()
mcp.tool(description=SEARCH_DESCRIPTIONS.get(variant, SEARCH_DESCRIPTIONS["B"]))(
    search_glossary
)


@mcp.tool()
def get_term(term: str) -> dict:
    """用語の詳細を取得する。

    引数 term には用語名を正確に渡す（例: "MCP"、"RAG"）。
    定義・詳細説明・関連する講義回・関連用語を返す。
    登録されていない用語を渡すと、登録済み用語の一覧を含むエラーが返る。
    """
    return glossary.get_term(term)


@mcp.tool()
def make_quiz(term: str, num_choices: int = 4) -> dict:
    """用語の定義を当てる選択式クイズを1問作る。

    引数 term は対象の用語名、num_choices は選択肢の数（3〜5、既定4）。
    選択肢は定義文で、正解の位置は answer_index（0始まり）で返す。
    範囲外の num_choices や未登録の用語では、理由の分かるエラーが返る。
    """
    return glossary.make_quiz(term, num_choices)


@mcp.tool()
def list_terms() -> list[str]:
    """用語集に登録されている用語名の一覧を返す。"""
    return glossary.list_terms()


def main() -> None:
    parser = argparse.ArgumentParser(description="aie-glossary MCP server")
    parser.add_argument(
        "--http",
        action="store_true",
        help="Streamable HTTP で起動する（既定は stdio）",
    )
    args = parser.parse_args()
    if args.http:
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
