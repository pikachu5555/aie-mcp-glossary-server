"""MCP サーバーに対するプロトコルレベルのテスト。

講座の「実装」レベルが求める TestModel 相当の確認を、LLM の代わりに
MCP クライアントで直接行う（API キー不要）。

- 公開されているツールの一覧と名前
- 正常系の呼び出し（検索・詳細・クイズ生成）
- 異常系: 未登録の用語、範囲外の引数で、理由の分かるエラーが返ること
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
PARAMS = StdioServerParameters(
    command=sys.executable,
    args=["-m", "src.server"],
    cwd=str(ROOT),
)


def run_with_session(scenario) -> None:
    async def _main() -> None:
        async with stdio_client(PARAMS) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                await scenario(session)

    asyncio.run(_main())


def test_tools_are_listed() -> None:
    async def scenario(session: ClientSession) -> None:
        tools = (await session.list_tools()).tools
        names = {t.name for t in tools}
        assert {"search_glossary", "get_term", "make_quiz", "list_terms"} <= names
        for t in tools:
            assert t.description, f"{t.name} に説明文がない"

    run_with_session(scenario)


def test_search_and_get() -> None:
    async def scenario(session: ClientSession) -> None:
        r = await session.call_tool("search_glossary", {"query": "MCP"})
        assert not r.isError
        all_text = "".join(b.text for b in r.content if hasattr(b, "text"))
        assert '"MCP"' in all_text

        r = await session.call_tool("get_term", {"term": "RAG"})
        assert not r.isError
        assert "Retrieval-Augmented Generation" in r.content[0].text

    run_with_session(scenario)


def test_make_quiz_ok() -> None:
    async def scenario(session: ClientSession) -> None:
        r = await session.call_tool("make_quiz", {"term": "MCP", "num_choices": 3})
        assert not r.isError
        text = r.content[0].text
        assert "question" in text and "answer_index" in text

    run_with_session(scenario)


def test_unknown_term_returns_clear_error() -> None:
    async def scenario(session: ClientSession) -> None:
        r = await session.call_tool("get_term", {"term": "存在しない用語XYZ"})
        assert r.isError
        assert "登録されていません" in r.content[0].text

    run_with_session(scenario)


def test_out_of_range_num_choices_returns_clear_error() -> None:
    async def scenario(session: ClientSession) -> None:
        r = await session.call_tool("make_quiz", {"term": "MCP", "num_choices": 9})
        assert r.isError
        assert "3〜5" in r.content[0].text

    run_with_session(scenario)
