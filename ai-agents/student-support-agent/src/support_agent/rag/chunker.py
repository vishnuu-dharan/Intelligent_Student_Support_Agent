"""Split markdown policy documents into chunks that can be searched and cited.

Chunk ids have the form ``<source>#<section-slug>:<n>``, for example
``fee_policy#5-hall-ticket-withholding:0``. The part before the colon is the
section id, which is what workflows and answers cite.
"""

from __future__ import annotations

from dataclasses import dataclass

from support_agent.rag.text import normalize_space, slugify, split_sentences


@dataclass(frozen=True)
class Chunk:
    id: str
    source: str
    source_title: str
    section: str
    text: str

    @property
    def section_id(self) -> str:
        return self.id.rsplit(":", 1)[0]


def document_title(text: str, source: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return source.replace("_", " ").title()


def _split_long_sentence(sentence: str, max_chars: int) -> list[str]:
    if len(sentence) <= max_chars:
        return [sentence]
    parts: list[str] = []
    current = ""
    for word in sentence.split():
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= max_chars:
            current = f"{current} {word}"
        else:
            parts.append(current)
            current = word
    if current:
        parts.append(current)
    return parts


def _tail_overlap(
    sentences: list[str], next_sentence: str, overlap: int, max_chars: int
) -> list[str]:
    if overlap <= 0:
        return []
    kept: list[str] = []
    for sent in reversed(sentences):
        candidate = [sent, *kept]
        if len(" ".join(candidate)) > overlap:
            break
        if len(" ".join([*candidate, next_sentence])) > max_chars:
            break
        kept = candidate
    return kept


def chunk_markdown(
    text: str,
    source: str,
    *,
    max_chars: int = 500,
    overlap: int = 80,
) -> list[Chunk]:
    """Return the chunks of one markdown document, in document order."""
    title = document_title(text, source)
    sections: list[tuple[str, str]] = []
    heading = title
    lines: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            if lines:
                sections.append((heading, normalize_space(" ".join(lines))))
                lines = []
            heading = stripped.lstrip("#").strip()
        elif stripped:
            lines.append(stripped)
    if lines:
        sections.append((heading, normalize_space(" ".join(lines))))

    chunks: list[Chunk] = []
    for sec_heading, body in sections:
        units: list[str] = []
        for sentence in split_sentences(body):
            units.extend(_split_long_sentence(sentence, max_chars))

        current: list[str] = []
        for unit in units:
            if current and len(" ".join([*current, unit])) > max_chars:
                chunks.append(_make_chunk(source, title, sec_heading, " ".join(current), chunks))
                current = [*_tail_overlap(current, unit, overlap, max_chars), unit]
            else:
                current.append(unit)
        if current:
            chunks.append(_make_chunk(source, title, sec_heading, " ".join(current), chunks))

    return chunks


def _make_chunk(
    source: str, title: str, heading: str, text: str, existing: list[Chunk]
) -> Chunk:
    section_id = f"{source}#{slugify(heading)}"
    index = sum(1 for c in existing if c.section_id == section_id)
    return Chunk(
        id=f"{section_id}:{index}",
        source=source,
        source_title=title,
        section=heading,
        text=text,
    )
