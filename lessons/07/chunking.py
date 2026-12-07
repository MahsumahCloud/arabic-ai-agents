"""Lesson 07: cut documents into chunks that are small enough to retrieve and big enough to mean something.

Rules used here:
  - split on headings first: a chunk never mixes two sections
  - inside a section, group whole paragraphs up to max_chars (never cut a sentence)
  - when a section needs more than one chunk, the next chunk repeats the last
    paragraph of the previous one (overlap), so an idea that spans two
    paragraphs is not lost at the border
  - every chunk remembers its file, its heading path, and a stable id like
    "lab.md#3", which is what the model cites
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"


@dataclass(frozen=True)
class Chunk:
    id: str       # "lab.md#3": file name + position, stable while the file is unchanged
    doc: str      # "lab.md"
    title: str    # heading path: "معمل النادي وقواعده › حجز الأجهزة"
    text: str     # the paragraphs themselves

    def for_index(self) -> str:
        """What we search: the heading path + the text, so «الرسوم» matches a chunk under that heading."""
        return f"{self.title}\n{self.text}"


def _sections(markdown: str) -> list[tuple[str, list[str]]]:
    """[(heading path, [paragraph, ...]), ...] in document order."""
    sections: list[tuple[str, list[str]]] = []
    path: list[str] = []
    paragraphs: list[str] = []
    buffer: list[str] = []

    def end_paragraph():
        if buffer:
            paragraphs.append(" ".join(buffer))
            buffer.clear()

    def end_section():
        end_paragraph()
        if paragraphs:
            sections.append((" › ".join(path), paragraphs.copy()))
            paragraphs.clear()

    for raw in markdown.splitlines():
        line = raw.strip()
        if line.startswith("#"):
            end_section()
            level = len(line) - len(line.lstrip("#"))
            del path[level - 1:]
            path.append(line.lstrip("#").strip())
        elif not line:
            end_paragraph()
        else:
            buffer.append(line)
    end_section()
    return sections


def chunk_text(doc: str, markdown: str, max_chars: int = 500) -> list[Chunk]:
    if max_chars < 50:
        raise ValueError("max_chars is too small to hold a paragraph")
    chunks: list[Chunk] = []
    for title, paragraphs in _sections(markdown):
        current: list[str] = []
        for paragraph in paragraphs:
            if current and len("\n".join(current + [paragraph])) > max_chars:
                chunks.append(Chunk(f"{doc}#{len(chunks) + 1}", doc, title, "\n".join(current)))
                current = [current[-1]]  # overlap: carry the last paragraph over
                if len("\n".join(current + [paragraph])) > max_chars:
                    current = []          # the overlap alone would not fit: drop it
            current.append(paragraph)
        if current:
            chunks.append(Chunk(f"{doc}#{len(chunks) + 1}", doc, title, "\n".join(current)))
    return chunks


def load_chunks(directory: Path = KNOWLEDGE_DIR, max_chars: int = 500) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(Path(directory).glob("*.md")):
        chunks.extend(chunk_text(path.name, path.read_text(encoding="utf-8"), max_chars))
    return chunks
