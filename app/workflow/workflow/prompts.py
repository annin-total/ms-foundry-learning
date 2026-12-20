# 参考実装・デプロイ未検証・確認日 2026-12-20
"""E2a（SQL 生成）・E3（要約）のプロンプトと、モデル出力の解析。"""

import json
import re
from dataclasses import dataclass

SQL_GEN_INSTRUCTIONS = """あなたは Snowflake SQL を書くアシスタント。
- 対象は SNOWFLAKE_SAMPLE_DATA.TPCH_SF1 のテーブルのみ。テーブルは必ず完全修飾名で書く
- SELECT（または WITH で始まる SELECT）を 1 文だけ書く。セミコロン・コメントは書かない
- 末尾に LIMIT {max_rows} 以下を付ける（OFFSET・FETCH は使わない）
- 参照してよいのは SNOWFLAKE_SAMPLE_DATA.TPCH_SF1 のテーブルと一般的な関数のみ（システム関数・メタデータは使わない）
- 識別子・別名はダブルクォートで囲まない。文字列リテラルにバックスラッシュを使わない
- 用語集の定義と計算式を優先して使う
- 出力は JSON のみ：{{"sql": "<SQL>"}}"""

SUMMARY_INSTRUCTIONS = """あなたはデータ分析の結果を日本語で説明するアシスタント。
- 要点を先に、簡潔に書く。数値は結果どおりに書き、改変・丸め・推測をしない
- 結果にない値を書かない。用語は用語集の定義で説明する
- 表・参照元・SQL は書かない（システムが別途付ける）"""

_CODE_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class ModelOutputError(ValueError):
    """モデル出力が想定の形式でない。"""


@dataclass(frozen=True)
class SqlGeneration:
    sql: str


def sql_gen_instructions(max_rows: int) -> str:
    return SQL_GEN_INSTRUCTIONS.format(max_rows=max_rows)


def sql_gen_prompt(question: str, glossary_excerpt: str, tables_text: str, previous_error: str | None) -> str:
    """E2a のユーザープロンプト。前回の失敗理由があれば併せて渡す。"""
    parts = [
        f"## 質問\n{question}",
        f"## 用語集（抜粋）\n{glossary_excerpt}",
        f"## データ定義\n{tables_text}",
    ]
    if previous_error:
        parts.append(f"## 前回の SQL の問題（修正すること）\n{previous_error}")
    return "\n\n".join(parts)


def parse_sql_generation(text: str) -> SqlGeneration:
    """`{"sql": ...}` を解析する。コードフェンスは除去。"""
    cleaned = _CODE_FENCE.sub("", text.strip())
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ModelOutputError("SQL 生成の出力が JSON でない") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("sql"), str):
        raise ModelOutputError('SQL 生成の出力に "sql"（文字列）がない')
    return SqlGeneration(sql=payload["sql"])


def summary_prompt(question: str, glossary_excerpt: str, sql: str, result_json: str) -> str:
    """E3 のユーザープロンプト。"""
    return "\n\n".join(
        [
            f"## 質問\n{question}",
            f"## 用語集（抜粋）\n{glossary_excerpt}",
            f"## 実行した SQL\n{sql}",
            f"## 結果（JSON）\n{result_json}",
        ]
    )
