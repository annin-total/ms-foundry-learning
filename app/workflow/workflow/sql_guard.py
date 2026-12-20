# 参考実装・デプロイ未検証・確認日 2026-12-20
"""生成 SQL の安全策（設計書 §8.5）：SELECT/WITH のみ、単一文、参照先・関数の制限、行数の上限。

最終防御は MCP ツールの read_only とロール FDYLAB_READER の権限。ここは誤った SQL を早く弾く一次防御。
"""

import re

_STRING_LITERAL = re.compile(r"'(?:[^']|'')*'")
_FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|CREATE|ALTER|DROP|TRUNCATE|UNDROP|GRANT|REVOKE|COPY|PUT|GET|"
    r"REMOVE|CALL|EXECUTE|USE|SET|UNSET|BEGIN|COMMIT|ROLLBACK|SHOW|DESCRIBE|LIST)\b",
    re.IGNORECASE,
)
# システム関数・メタデータ・AI 関数・ステージ・行生成など、照会対象（TPCH_SF1）以外への参照
_FORBIDDEN_REFERENCES = re.compile(
    r"\bSNOWFLAKE\s*\.|\bCORTEX\s*\.|\bSYSTEM\$|\bINFORMATION_SCHEMA\b|\bACCOUNT_USAGE\b|"
    r"\bGENERATOR\b|\bRESULT_SCAN\b|\bGET_PRESIGNED_URL\b|\bBUILD_\w*URL\b|\bIDENTIFIER\b|\bTABLE\s*\(|@|"
    r"\bAI_\w+\s*\(|\bPROMPT\s*\(|\bTO_FILE\s*\(|"
    # 旧来の Cortex 関数名（TRANSLATE は通常の文字列関数と同名のため対象外）
    r"\b(?:COMPLETE|SUMMARIZE|SENTIMENT|EXTRACT_ANSWER|CLASSIFY_TEXT|COUNT_TOKENS|EMBED_\w+|PARSE_DOCUMENT|SPLIT_TEXT\w*)\s*\(",
    re.IGNORECASE,
)
_LEADING = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)
_SIMPLE_TRAILING_LIMIT = re.compile(r"\bLIMIT\s+(\d+)\s*$", re.IGNORECASE)
_PAGING = re.compile(r"\b(OFFSET|FETCH)\b", re.IGNORECASE)
_TABLE_REF = re.compile(r"\bSNOWFLAKE_SAMPLE_DATA\.TPCH_SF1\.([A-Z_]+)\b", re.IGNORECASE)


class SqlRejected(ValueError):
    """安全策に違反した SQL。メッセージは SQL の再生成時にモデルへ返す。"""


def validate_sql(sql: str, max_rows: int) -> str:
    """検証済みで行数の上限を保証した SQL を返す。違反は SqlRejected。"""
    body = sql.strip()
    if body.endswith(";"):
        body = body[:-1].rstrip()
    if not body:
        raise SqlRejected("SQL が空")
    # バックスラッシュのエスケープは文字列リテラルの判定をずらすため一律に拒否する
    if "\\" in body:
        raise SqlRejected("バックスラッシュを含む SQL は実行できない")
    # $$ で囲む文字列は単引用符のマスクとずれるため、$ を含む SQL は一律に拒否する
    if "$" in body:
        raise SqlRejected("$ を含む SQL は実行できない")

    masked = _mask(body)
    # 引用符付き識別子は参照先の判定をすり抜けるため拒否する（TPC-H の列・表は引用符不要）
    if '"' in masked:
        raise SqlRejected("引用符付き識別子（\"...\"）は使えない")
    if ";" in masked:
        raise SqlRejected("複数の文は実行できない（セミコロンを含む）")
    if "--" in masked or "/*" in masked or "//" in masked:
        raise SqlRejected("コメントを含む SQL は実行できない")
    if not _LEADING.match(masked):
        raise SqlRejected("SELECT または WITH で始まる SQL のみ実行できる")
    keyword = _FORBIDDEN_KEYWORDS.search(masked)
    if keyword:
        raise SqlRejected(f"読み取り以外のキーワード {keyword.group(1).upper()} を含む")
    reference = _FORBIDDEN_REFERENCES.search(masked)
    if reference:
        raise SqlRejected(f"照会対象以外への参照 {reference.group(0).upper()} を含む")
    return _apply_limit(body, masked, max_rows)


def extract_tables(sql: str) -> list[str]:
    """完全修飾で参照されたテーブル名を出現順・重複なしで返す。"""
    seen: dict[str, None] = {}
    for match in _TABLE_REF.finditer(_mask(sql)):
        seen.setdefault(match.group(1).upper(), None)
    return list(seen)


def _mask(sql: str) -> str:
    """文字列リテラルの中身を空にして、キーワード判定の誤検知を防ぐ。"""
    return _STRING_LITERAL.sub("''", sql)


def _apply_limit(body: str, masked: str, max_rows: int) -> str:
    """末尾が単純な LIMIT k（k ≦ 上限）ならそのまま。それ以外は外側を包んで上限を付ける。

    包むと内側の ORDER BY の順序が保証されないため、モデルには LIMIT を付けるよう指示している。
    """
    match = _SIMPLE_TRAILING_LIMIT.search(masked)
    if match and not _PAGING.search(masked) and int(match.group(1)) <= max_rows:
        return body
    return f"SELECT * FROM (\n{body}\n) LIMIT {max_rows}"
