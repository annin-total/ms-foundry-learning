# 参考実装・デプロイ未検証・確認日 2026-12-20
"""同梱した用語集・データ定義の読み込みと、質問に関係する用語の抽出（E1）。"""

import re
from dataclasses import dataclass
from pathlib import Path

GLOSSARY_FILE = "glossary.md"
TABLES_FILE = "tables.md"
_HEADING = re.compile(r"^## (?P<name>.+?)\s*$", re.MULTILINE)
_ALIASES = re.compile(r"別名：(?P<aliases>[^）)]+)")


@dataclass(frozen=True)
class Term:
    name: str
    aliases: tuple[str, ...]
    section: str


@dataclass(frozen=True)
class Glossary:
    full_text: str
    tables_text: str
    terms: tuple[Term, ...]


@dataclass(frozen=True)
class GlossaryMatch:
    term_names: list[str]
    excerpt: str


def load_glossary(directory: Path) -> Glossary:
    """用語集とデータ定義を読む。ファイルがなければ例外（起動時の Fail Fast）。"""
    glossary_path = directory / GLOSSARY_FILE
    tables_path = directory / TABLES_FILE
    missing = [str(p) for p in (glossary_path, tables_path) if not p.is_file()]
    if missing:
        raise FileNotFoundError(
            f"用語集が見つからない：{missing}。deploy-agent が data/glossary/ をコピーする（README 参照）"
        )
    full_text = glossary_path.read_text(encoding="utf-8")
    return Glossary(
        full_text=full_text,
        tables_text=tables_path.read_text(encoding="utf-8"),
        terms=parse_terms(full_text),
    )


def parse_terms(text: str) -> tuple[Term, ...]:
    """`## 見出し` ごとに 1 用語として分割する。"""
    headings = list(_HEADING.finditer(text))
    terms: list[Term] = []
    for i, match in enumerate(headings):
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        section = text[match.start() : end].strip()
        alias_match = _ALIASES.search(section)
        aliases = (
            tuple(a.strip() for a in alias_match.group("aliases").split("、") if a.strip())
            if alias_match
            else ()
        )
        terms.append(Term(name=match.group("name"), aliases=aliases, section=section))
    return tuple(terms)


def match_terms(glossary: Glossary, question: str) -> GlossaryMatch:
    """質問に用語名か別名を含む用語を返す。該当なしなら全文。"""
    folded = question.casefold()
    hits = [
        term
        for term in glossary.terms
        if any(word.casefold() in folded for word in (term.name, *term.aliases))
    ]
    if not hits:
        return GlossaryMatch(term_names=[], excerpt=glossary.full_text)
    return GlossaryMatch(
        term_names=[t.name for t in hits],
        excerpt="\n\n".join(t.section for t in hits),
    )
