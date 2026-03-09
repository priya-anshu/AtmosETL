"""Generate a final PDF report from project documentation files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from fpdf import FPDF

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = PROJECT_ROOT / "docs"
OUTPUT_PDF = DOCS_DIR / "AtmosETL_Final_Report.pdf"
OUTPUT_MD = DOCS_DIR / "AtmosETL_Final_Report.md"

SOURCE_FILES = [
    DOCS_DIR / "01_project_overview.md",
    DOCS_DIR / "02_setup_installation.md",
    DOCS_DIR / "03_architecture_overview.md",
    DOCS_DIR / "04_api_integration_guide.md",
    DOCS_DIR / "05_database_schema.md",
    DOCS_DIR / "06_etl_workflow.md",
    DOCS_DIR / "07_reporting_monitoring.md",
    DOCS_DIR / "08_troubleshooting.md",
    DOCS_DIR / "09_deployment_guide.md",
    DOCS_DIR / "10_submission_checklist.md",
    DOCS_DIR / "11_submission_notes.md",
]


@dataclass(frozen=True)
class ChecklistStatus:
    """Parsed checklist summary."""

    completed: list[str]
    pending: list[str]


class ReportPDF(FPDF):
    """Simple PDF renderer with footer page numbers."""

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Helvetica", size=8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def write_block(
    pdf: ReportPDF, text: str, height: float = 6, font: str = "Helvetica", style: str = "", size: int = 10
) -> None:
    """Write one text block and reset cursor to left margin for next line."""
    pdf.set_font(font, style=style, size=size)
    pdf.multi_cell(0, height, text, new_x="LMARGIN", new_y="NEXT")


def parse_checklist_status(checklist_path: Path) -> ChecklistStatus:
    """Extract done/pending checklist lines from markdown file."""
    completed: list[str] = []
    pending: list[str] = []
    pattern = re.compile(r"^- \[([ xX])\] (.+)$")

    for raw_line in checklist_path.read_text(encoding="utf-8").splitlines():
        match = pattern.match(raw_line.strip())
        if not match:
            continue
        state, item = match.groups()
        if state.lower() == "x":
            completed.append(item)
        else:
            pending.append(item)
    return ChecklistStatus(completed=completed, pending=pending)


def normalize_markdown_text(raw_line: str) -> str:
    """Convert markdown-heavy line to plain text for PDF output."""
    line = raw_line.replace("`", "")
    line = line.replace("**", "")
    line = line.replace("|--", "-")
    return line.rstrip()


def add_title_page(pdf: ReportPDF, checklist_status: ChecklistStatus) -> None:
    """Render report title and status summary."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    pdf.add_page()
    write_block(pdf, "AtmosETL Final Project Report", height=12, style="B", size=20)
    pdf.ln(3)

    write_block(pdf, f"Generated: {now}", height=7, size=11)
    write_block(pdf, "Project: Month 3 - Database Management and APIs", height=7, size=11)
    pdf.ln(4)

    write_block(pdf, "Submission Status Summary", height=8, style="B", size=13)

    overall_status = (
        "NOT COMPLETE" if checklist_status.pending else "COMPLETE"
    )
    write_block(pdf, f"Current status: {overall_status}", height=7, size=11)
    write_block(
        pdf,
        f"Checklist completed items: {len(checklist_status.completed)}",
        height=7,
        size=11,
    )
    write_block(
        pdf,
        f"Checklist pending items: {len(checklist_status.pending)}",
        height=7,
        size=11,
    )
    pdf.ln(2)

    if checklist_status.pending:
        write_block(pdf, "Pending items:", height=7, style="B", size=11)
        for item in checklist_status.pending:
            write_block(pdf, f"- {item}", height=6, size=10)


def render_markdown_file(pdf: ReportPDF, path: Path) -> None:
    """Render markdown content into PDF with basic heading styles."""
    lines = path.read_text(encoding="utf-8").splitlines()
    in_code_block = False

    pdf.add_page()
    for raw in lines:
        line = normalize_markdown_text(raw)

        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            continue

        if in_code_block:
            write_block(pdf, line or " ", height=5, font="Courier", size=9)
            continue

        if line.startswith("# "):
            write_block(pdf, line[2:].strip(), height=9, style="B", size=16)
            pdf.ln(1)
        elif line.startswith("## "):
            write_block(pdf, line[3:].strip(), height=8, style="B", size=13)
        elif line.startswith("### "):
            write_block(pdf, line[4:].strip(), height=7, style="B", size=11)
        else:
            write_block(pdf, line if line else " ", height=6, size=10)


def build_consolidated_markdown(checklist_status: ChecklistStatus) -> str:
    """Build consolidated markdown text used for archive and sharing."""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = "NOT COMPLETE" if checklist_status.pending else "COMPLETE"
    pending_lines = "\n".join(f"- {item}" for item in checklist_status.pending) or "- None"

    parts: list[str] = [
        "# AtmosETL Final Project Report",
        f"Generated: {generated_at}",
        "",
        "## Submission Status",
        f"- Status: **{status}**",
        f"- Checklist completed: **{len(checklist_status.completed)}**",
        f"- Checklist pending: **{len(checklist_status.pending)}**",
        "",
        "### Pending Items",
        pending_lines,
        "",
    ]

    for path in SOURCE_FILES:
        parts.append(f"---\n\n## Source: `{path.name}`\n")
        parts.append(path.read_text(encoding="utf-8"))
        parts.append("")

    return "\n".join(parts)


def main() -> None:
    """Generate final markdown and PDF report artifacts."""
    checklist_status = parse_checklist_status(DOCS_DIR / "10_submission_checklist.md")
    consolidated = build_consolidated_markdown(checklist_status)
    OUTPUT_MD.write_text(consolidated, encoding="utf-8")

    pdf = ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    add_title_page(pdf, checklist_status)

    for path in SOURCE_FILES:
        render_markdown_file(pdf, path)

    pdf.output(OUTPUT_PDF.as_posix())
    print(f"Created: {OUTPUT_MD}")
    print(f"Created: {OUTPUT_PDF}")


if __name__ == "__main__":
    main()
