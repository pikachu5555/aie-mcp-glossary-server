"""MCP クライアントのデモ（Streamable HTTP）。

先に別ターミナルで HTTP サーバーを起動しておく:
    python -m src.server --http     # http://127.0.0.1:8000/mcp

実行: python examples/http_client_demo.py
stdio 版 (client_demo.py) と同じ tools/list が返ることを確認する。
"""

from __future__ import annotations

import asyncio

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

URL = "http://127.0.0.1:8000/mcp"


def _no_env_proxy_factory(headers=None, timeout=None, auth=None):
    # localhost への接続で環境変数のプロキシ設定 (HTTP_PROXY 等) を使うと、
    # 実行環境によっては NO_PROXY の解釈に失敗して接続できないことがある。
    # ローカルサーバー相手では trust_env=False で明示的にプロキシを無効化する。
    kwargs = {"trust_env": False}
    if headers is not None:
        kwargs["headers"] = headers
    if timeout is not None:
        kwargs["timeout"] = timeout
    if auth is not None:
        kwargs["auth"] = auth
    return httpx.AsyncClient(**kwargs)


async def main() -> None:
    async with streamablehttp_client(
        URL, httpx_client_factory=_no_env_proxy_factory
    ) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            print(f"=== HTTP 経由の tools/list（{URL}） ===")
            for t in tools:
                print(f"- {t.name}")
            r = await session.call_tool("search_glossary", {"query": "評価"})
            print("--- search_glossary({'query': '評価'}) isError:", r.isError)
            for block in r.content:
                print(getattr(block, "text", str(block)))


if __name__ == "__main__":
    asyncio.run(main())
