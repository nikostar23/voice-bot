"""Простой перенос Markdown-документа в DOCX для загрузки в Google Docs."""

import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.shared import Cm, Pt, RGBColor


def add_runs(paragraph, text: str, mono: bool = False) -> None:
    """Поддержка **жирного** внутри абзаца."""
    parts = text.split("**")
    for index, part in enumerate(parts):
        if not part:
            continue
        run = paragraph.add_run(part)
        run.bold = index % 2 == 1
        run.font.size = Pt(11)
        run.font.name = "Consolas" if mono else "Calibri"
        if mono:
            run.font.color.rgb = RGBColor(0x1F, 0x2A, 0x37)


def expand_includes(source: Path, text: str) -> str:
    rendered = []
    for line in text.splitlines():
        if line.startswith("{{include:") and line.endswith("}}"):
            name = line[len("{{include:") : -2].strip()
            included = (source.parent / name).read_text(encoding="utf-8").strip()
            rendered.append(included)
        else:
            rendered.append(line)
    return "\n".join(rendered)


def is_table_line(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("|") and stripped.endswith("|")


def is_separator_row(line: str) -> bool:
    cells = parse_row(line)
    if not cells:
        return False
    return all(set(cell) <= set("-:") and "-" in cell for cell in cells)


def parse_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def add_table(document: Document, rows: list[list[str]]) -> None:
    if not rows:
        return
    width = max(len(row) for row in rows)
    table = document.add_table(rows=len(rows), cols=width)
    table.style = "Table Grid"
    for r_index, row in enumerate(rows):
        for c_index in range(width):
            value = row[c_index] if c_index < len(row) else ""
            cell = table.rows[r_index].cells[c_index]
            cell.text = ""
            paragraph = cell.paragraphs[0]
            run = paragraph.add_run(value.replace("**", ""))
            run.font.size = Pt(10)
            run.bold = r_index == 0
    document.add_paragraph()


def convert(source: Path, target: Path) -> None:
    document = Document()
    section = document.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)

    style = document.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(8)
    style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

    core = document.core_properties
    core.title = "Голос инструкции — документация ассистента"
    core.subject = "Учебный проект: озвучивание инструкций на русском языке"
    core.category = "Учебный проект"

    lines = expand_includes(source, source.read_text(encoding="utf-8")).splitlines()
    in_code = False
    code_buffer: list[str] = []

    def flush_code() -> None:
        nonlocal code_buffer
        if not code_buffer:
            return
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.left_indent = Cm(0.4)
        paragraph.paragraph_format.space_before = Pt(6)
        paragraph.paragraph_format.space_after = Pt(10)
        for index, code_line in enumerate(code_buffer):
            run = paragraph.add_run(code_line if code_line else " ")
            run.font.name = "Consolas"
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0x1F, 0x2A, 0x37)
            if index != len(code_buffer) - 1:
                run.add_break()
        code_buffer = []

    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        if line.startswith("```"):
            if in_code:
                flush_code()
                in_code = False
            else:
                in_code = True
            index += 1
            continue
        if in_code:
            code_buffer.append(line)
            index += 1
            continue
        if is_table_line(line):
            block = []
            while index < len(lines) and is_table_line(lines[index].rstrip()):
                block.append(lines[index].rstrip())
                index += 1
            parsed = [parse_row(item) for item in block]
            parsed = [row for row in parsed if not all(set(cell) <= set("-:") and "-" in cell for cell in row)]
            add_table(document, parsed)
            continue
        if not line.strip():
            index += 1
            continue
        if line.startswith("# "):
            document.add_heading(line[2:].strip(), level=1)
        elif line.startswith("## "):
            document.add_heading(line[3:].strip(), level=2)
        elif line.startswith("### "):
            document.add_heading(line[4:].strip(), level=3)
        elif line.startswith("- "):
            paragraph = document.add_paragraph(style="List Bullet")
            add_runs(paragraph, line[2:].strip())
        else:
            paragraph = document.add_paragraph()
            add_runs(paragraph, line)
        index += 1

    flush_code()
    target.parent.mkdir(parents=True, exist_ok=True)
    document.save(target)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    source = root / "docs" / "documentation.md"
    target = root / "docs" / "Голос_инструкции.docx"
    if len(sys.argv) == 3:
        source = Path(sys.argv[1])
        target = Path(sys.argv[2])
    convert(source, target)
    print(target)
