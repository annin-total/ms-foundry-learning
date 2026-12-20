# 参考実装・デプロイ未検証・確認日 2026-12-20
"""応答の組み立て（設計書 §8.4：回答本文・結果表・参照元）。"""

from collections.abc import Sequence

ACTION_REPHRASE = "質問を具体的に言い換えて再実行"
ACTION_CHECK_SNOWFLAKE = (
    "Snowflake の LOGIN_HISTORY_BY_USER で送信元 IP、PAT の状態（失効・期限切れ）、"
    "ネットワークルールの値を確認（構築手順書のトラブルシューティング）"
)
ACTION_CHECK_KEYVAULT = "実行 ID への Key Vault Secrets User の付与と反映待ち、Key Vault の PE・DNS を確認"
ACTION_RETRY_LATER = "時間をおいて再実行。続く場合はトレースで遅いステップを確認"
ACTION_NARROW = "列・行を絞って（集計や上位 N 件にして）再質問"


def build_answer(
    body: str,
    table_markdown: str,
    term_names: Sequence[str],
    tables: Sequence[str],
    sql: str,
) -> str:
    """回答本文、結果表、参照元（用語・テーブル・実行 SQL）を連結する。"""
    return "\n\n".join([body.strip(), table_markdown, references(term_names, tables, sql)])


def references(term_names: Sequence[str], tables: Sequence[str], sql: str) -> str:
    """参照元の節。参照元はテキストで本文に含める（R-F05）。"""
    terms_text = "、".join(term_names) if term_names else "（該当なし。用語集の全文を参照）"
    tables_text = "、".join(f"SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.{t}" for t in tables) if tables else "（不明）"
    return "\n".join(
        [
            "### 参照元",
            f"- 用語集：{terms_text}",
            f"- テーブル：{tables_text}",
            "- 実行 SQL：",
            "",
            "```sql",
            sql.strip(),
            "```",
        ]
    )


def build_error_answer(reason: str, next_action: str, sql: str | None = None) -> str:
    """エラー応答（原因と次の操作）。秘密情報を含めない。"""
    lines = ["回答を作成できなかった。", "", f"- 原因：{reason}", f"- 次の操作：{next_action}"]
    if sql:
        lines += ["", "最後に試した SQL：", "", "```sql", sql.strip(), "```"]
    return "\n".join(lines)
