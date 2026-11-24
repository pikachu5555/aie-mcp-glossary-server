"""用語集データの読み込みと、検索・詳細・クイズ生成の純粋ロジック。

MCP サーバー (server.py) からも、テストからも同じ関数を使う。
LLM は一切使わないので、API キーなしで全機能が動く。
"""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "glossary.json"


def load_glossary(path: Path = DATA_PATH) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


GLOSSARY: list[dict] = load_glossary()


def list_terms() -> list[str]:
    """登録されている用語名の一覧を返す。"""
    return [entry["term"] for entry in GLOSSARY]


def search_glossary(query: str) -> list[dict]:
    """用語名・読み・定義・詳細に対する部分一致検索。

    戻り値は用語名と定義の要約だけに絞る（モデルに渡す情報を小さく保つため）。
    """
    q = query.strip().lower()
    if not q:
        return []
    hits = []
    for entry in GLOSSARY:
        haystack = " ".join(
            [entry["term"], entry.get("reading", ""), entry["definition"], entry["details"]]
        ).lower()
        if q in haystack:
            hits.append({"term": entry["term"], "definition": entry["definition"]})
    return hits


def get_term(term: str) -> dict:
    """用語の完全な情報を返す。存在しない場合は分かりやすいエラーを送出する。"""
    for entry in GLOSSARY:
        if entry["term"] == term:
            return entry
    known = "、".join(list_terms())
    raise ValueError(
        f"用語『{term}』は用語集に登録されていません。登録済みの用語: {known}"
    )


def make_quiz(term: str, num_choices: int = 4) -> dict:
    """用語の定義を当てる4択（3〜5択）クイズを決定的に生成する。

    - num_choices が 3〜5 の範囲外なら ValueError。
    - 存在しない用語なら get_term と同じ ValueError。
    - ダミー選択肢は同じ用語集の他用語の定義から、用語名のハッシュで
      決定的に選ぶ（同じ入力には同じクイズが返る）。
    """
    if not (3 <= num_choices <= 5):
        raise ValueError(
            f"num_choices は 3〜5 で指定してください（受け取った値: {num_choices}）"
        )
    entry = get_term(term)  # 存在しない用語はここで ValueError
    others = [e for e in GLOSSARY if e["term"] != term]
    seed = int(hashlib.sha256(term.encode("utf-8")).hexdigest(), 16)
    rng = random.Random(seed)
    distractors = rng.sample(others, k=num_choices - 1)
    choices = [entry["definition"]] + [d["definition"] for d in distractors]
    rng.shuffle(choices)
    answer_index = choices.index(entry["definition"])
    return {
        "question": f"次の説明に当てはまる用語はどれか。\n{entry['definition']}",
        "choices": choices,
        "answer_index": answer_index,
        "answer_term": term,
        "note": "選択肢は定義文そのもの。answer_index は0始まり。",
    }
