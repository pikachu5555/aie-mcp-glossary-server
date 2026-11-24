"""docstring（ツールの説明文）A/B 比較実験。

DOCSTRING_VARIANT=A（最小限の説明）と =B（使い方まで書いた説明）で
サーバーを起動し、tools/list でモデルに見える search_glossary の
説明文がどう変わるかを記録する。

LLM は使わない。比べるのは「モデルに見えている入力そのもの」であり、
実際のモデルの選好は API キーがある環境で別途確かめる必要がある。

実行: python examples/eval_docstrings.py
出力: results/docstring_ab.md にも保存する。
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def get_search_description(variant: str) -> str:
    env = dict(os.environ, DOCSTRING_VARIANT=variant)
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.server"],
        cwd=str(ROOT),
        env=env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            tool = next(t for t in tools if t.name == "search_glossary")
            return tool.description or ""


async def main() -> None:
    desc_a = await get_search_description("A")
    desc_b = await get_search_description("B")
    lines = [
        "# docstring A/B 比較（search_glossary）",
        "",
        "tools/list でモデルに見える説明文そのものの比較。LLM は未使用。",
        "",
        f"## バリアントA（{len(desc_a)}字）",
        "",
        desc_a,
        "",
        f"## バリアントB（{len(desc_b)}字）",
        "",
        desc_b,
        "",
        "## 観察",
        "",
        "- A は「何をするツールか」しか伝わらない。引数 query に文を入れる／"
        "用語名が分かるのに検索を使う、といった誤用を防ぐ情報がない。",
        "- B は引数の渡し方（単語1つ・部分一致）、戻り値の形、"
        "get_term との使い分けまで含む。代わりに説明文が長くなり、"
        "ツール全体でモデルに渡すトークン数は増える。",
        "- どちらが実際にモデルの呼び分けを良くするかは、同じ質問セットで"
        "LLM に試す比較（要 API キー）が別途必要で、本実験の範囲外。",
    ]
    text = "\n".join(lines) + "\n"
    out = ROOT / "results" / "docstring_ab.md"
    out.write_text(text, encoding="utf-8")
    print(text)
    print(f"[saved] {out}")


if __name__ == "__main__":
    asyncio.run(main())
