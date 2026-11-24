"""MCP クライアントのデモ（stdio）。

講座の `app.agent --mcp --list-tools` / `--trace` に対応する確認を、
LLM を使わずに行うスクリプト。

1. サーバーをサブプロセスで起動し、公開ツールの一覧（名前・説明・引数）を表示
2. ツールをいくつか呼び、呼び出しと結果をトレース表示
3. わざとエラーになる呼び出し（未登録の用語、範囲外の引数）をして、
   MCP 越しのエラーがクライアントにどう見えるかを表示

実行: python examples/client_demo.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def show_result(label: str, result) -> None:
    print(f"--- {label}")
    print(f"    isError: {result.isError}")
    for block in result.content:
        text = getattr(block, "text", str(block))
        for line in text.splitlines():
            print(f"    {line}")


async def main() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.server"],
        cwd=str(ROOT),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            print("=== tools/list（モデルに見えているツール） ===")
            tools = (await session.list_tools()).tools
            for t in tools:
                props = list(t.inputSchema.get("properties", {}).keys())
                print(f"- {t.name}  args={props}")
                print(f"  説明: {t.description}")

            print()
            print("=== ツール呼び出しトレース ===")
            r = await session.call_tool("search_glossary", {"query": "MCP"})
            show_result("search_glossary({'query': 'MCP'})", r)

            r = await session.call_tool("get_term", {"term": "A2A"})
            show_result("get_term({'term': 'A2A'})", r)

            r = await session.call_tool(
                "make_quiz", {"term": "MCP", "num_choices": 4}
            )
            show_result("make_quiz({'term': 'MCP', 'num_choices': 4})", r)

            print()
            print("=== エラーの見え方 ===")
            r = await session.call_tool("get_term", {"term": "量子コンピュータ"})
            show_result("get_term({'term': '量子コンピュータ'})  # 未登録", r)

            r = await session.call_tool(
                "make_quiz", {"term": "MCP", "num_choices": 9}
            )
            show_result("make_quiz({'term': 'MCP', 'num_choices': 9})  # 範囲外", r)


if __name__ == "__main__":
    asyncio.run(main())
