"""第3回: エージェントに持たせるツール。

ここに書いた関数の docstring と型ヒントが、そのままモデルへの「ツールの説明文」になる。
説明文を書き換えると、モデルがツールを使うかどうか・どんな引数で呼ぶかが変わる。
"""

import json
from functools import cache
from pathlib import Path

from app.config import api_error_message
from mcp.server.mcpserver.exceptions import ToolError
import random

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MAX_RESULTS = 3


@cache
def load_glossary() -> list[dict]:
    with open(DATA_DIR / "glossary.json", encoding="utf-8") as f:
        return json.load(f)["terms"]


def _normalize(text: str) -> str:
    return text.casefold().replace(" ", "").replace("　", "")


def _names(entry: dict) -> list[str]:
    return [_normalize(entry["term"]), _normalize(entry["id"])] + [
        _normalize(a) for a in entry["aliases"]
    ]


def search_glossary(query: str) -> str:
    """講座の用語集から用語を検索し、定義と、どの回で扱うかを返す。

    AIエンジニアリングの用語や、この講座（AIE2026）に固有の言葉について
    答える前に使うこと。query には調べたい用語を1つだけ入れる（例: "LoRA"）。
    """
    q = _normalize(query)
    if not q:
        return "検索語が空です。調べたい用語を1つ指定してください。"
    glossary = load_glossary()

    exact = [e for e in glossary if q in _names(e)]
    # 「r」のような短い別名が何にでも当たらないよう、名前側が短いものは除く
    partial = [
        e for e in glossary
        if e not in exact and any(q in n or (len(n) >= 3 and n in q) for n in _names(e))
    ]
    in_definition = [
        e for e in glossary
        if e not in exact and e not in partial and q in _normalize(e["definition"])
    ]
    hits = (exact + partial + in_definition)[:MAX_RESULTS]

    if not hits:
        return f"用語集に「{query}」は見つかりませんでした。"
    return json.dumps(
        [
            {
                "term": e["term"],
                "lecture": e["lecture"],
                "definition": e["definition"],
                "related": e["related"],
            }
            for e in hits
        ],
        ensure_ascii=False,
    )


def get_lecture_summary(lecture: int) -> str:
    """指定した回（1始まりの整数）の講義の要点を返す。

    「第3回では何を学ぶ？」のように、回の内容や関係を聞かれたときに使う。
    """
    path = DATA_DIR / "lectures" / f"{lecture:02d}.md"
    if not path.exists():
        available = sorted(p.stem for p in (DATA_DIR / "lectures").glob("*.md"))
        return f"第{lecture}回の要点はまだありません。用意されている回: {', '.join(available)}"
    return path.read_text(encoding="utf-8")


def search_materials(query: str) -> str:
    """第1〜3回の本講義資料を検索し、関連ページの本文・タイトル・ページ番号を返す。

    queryに調べたい内容を指定する。
    """
    from google.genai.errors import APIError
    import sqlite3
    from app.retrieval import search

    try:
        return json.dumps({"results": search(query)}, ensure_ascii=False)
    except (ValueError, FileNotFoundError, sqlite3.Error) as e:
        return json.dumps({"error": str(e), "results": []}, ensure_ascii=False)
    except APIError as e:
        return json.dumps({"error": api_error_message(e.code), "results": []}, ensure_ascii=False)


def browse_tree(node_id: str | None = None) -> str:
    """目次とページの先頭文を返す。ページIDを指定すると全文を返す。

    最初はnode_idを省略する。続いて返されたIDを指定して目次をたどる。
    """
    from app.retrieval import browse_tree as browse

    try:
        return json.dumps(browse(node_id), ensure_ascii=False)
    except (ValueError, OSError) as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


def search_graph(query: str) -> str:
    """資料を検索し、前後ページ・共通用語をたどって関連ページの本文と引用情報を返す。

    queryに調べたい内容を指定する。
    """
    import sqlite3
    from google.genai.errors import APIError
    from app.retrieval import search_graph as search

    try:
        return json.dumps(search(query), ensure_ascii=False)
    except (ValueError, OSError, sqlite3.Error) as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)
    except APIError as e:
        return json.dumps({"error": api_error_message(e.code)}, ensure_ascii=False)

QUIZ_MAX_QUESTIONS = 5


def make_quiz(lecture: int, num_questions: int = 3) -> str:
    """指定した回（1始まりの整数）の用語集から、定義を読んで用語を選ぶ4択クイズを作る。

    「第2回のクイズを作って」のように、復習用の問題を頼まれたときに使う。
    num_questions は 1〜5（既定 3）。用語集に用語がない回を指定すると、クイズを作れる回の一覧を返す。
    返り値は問題・選択肢（A〜D）・最後に解答をまとめた Markdown。
    """
    terms = load_glossary()
    available = sorted({t["lecture"] for t in terms})

    if not 1 <= num_questions <= QUIZ_MAX_QUESTIONS:
        raise ToolError(
            f"num_questions は 1〜{QUIZ_MAX_QUESTIONS} の整数で指定してください（入力: {num_questions}）。"
        )
    pool = [t for t in terms if t["lecture"] == lecture]
    if not pool:
        raise ToolError(
            f"第{lecture}回の用語は用語集にないため、クイズを作れません。"
            f"lecture には {', '.join(map(str, available))} のどれかを指定してください。"
        )

    rng = random.Random(lecture)            # 同じ回なら毎回同じ問題（テスト・比較しやすい）
    picked = rng.sample(pool, min(num_questions, len(pool)))
    lines, answers = [f"## 第{lecture}回 用語クイズ（{len(picked)}問）"], []
    for i, term in enumerate(picked, 1):
        others = [t["term"] for t in pool if t["id"] != term["id"]]
        options = rng.sample(others, 3) + [term["term"]]
        rng.shuffle(options)
        letter = "ABCD"[options.index(term["term"])]
        lines.append(f"\nQ{i}. 次の説明に当てはまる用語は？\n{term['definition']}")
        lines += [f"{'ABCD'[j]}. {opt}" for j, opt in enumerate(options)]
        answers.append(f"Q{i}: {letter}（{term['term']}）")
    lines.append("\n### 解答\n" + "\n".join(answers))
    return "\n".join(lines)