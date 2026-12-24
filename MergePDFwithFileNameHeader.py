#!/usr/bin/env python3 

#!/usr/bin/env python3
"""
Merge all PDF files in a directory into a single PDF.
Each page is annotated with its source filename at the top-right corner.
Supports Japanese filenames using ReportLab's built-in CID fonts.
"""

import os
import argparse
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont


DEFAULT_JP_FONT = "HeiseiKakuGo-W5"  # Japanese Gothic (built-in CID font)


def register_japanese_font(font_name: str) -> None:
    """
    Register a CID font for Japanese text rendering.
    This does not require an external font file.
    """
    # Register only once
    if font_name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(UnicodeCIDFont(font_name))


def fit_text_right(text: str, font_name: str, font_size: int, max_width: float) -> str:
    """
    Truncate the text with an ellipsis so it fits within max_width.
    """
    if pdfmetrics.stringWidth(text, font_name, font_size) <= max_width:
        return text

    ell = "…"
    # Simple linear truncation (fast enough for filenames)
    for i in range(len(text), 0, -1):
        candidate = text[:i] + ell
        if pdfmetrics.stringWidth(candidate, font_name, font_size) <= max_width:
            return candidate

    return ell


def create_overlay(text: str, page_width: float, page_height: float,
                   font_name: str, font_size: int, margin: float) -> "pypdf._page.PageObject":
    """
    Create a single-page PDF overlay that draws text at the top-right corner.
    """
    packet = BytesIO()
    c = canvas.Canvas(packet, pagesize=(page_width, page_height))

    # Ensure the font is available
    register_japanese_font(font_name)

    # Compute placement and available width
    x = page_width - margin
    y = page_height - margin
    max_width = page_width - 2 * margin

    text_fit = fit_text_right(text, font_name, font_size, max_width)

    c.setFont(font_name, font_size)
    c.drawRightString(x, y, text_fit)
    c.save()

    packet.seek(0)
    return PdfReader(packet).pages[0]


def merge_pdfs(input_dir: str, output_pdf: str,
               font_name: str, font_size: int, margin: float) -> None:
    """
    Merge all PDF files in a directory into one PDF.
    Each page is stamped with the source filename.
    """
    writer = PdfWriter()

    for filename in sorted(os.listdir(input_dir)):
        if not filename.lower().endswith(".pdf"):
            continue

        filepath = os.path.join(input_dir, filename)
        reader = PdfReader(filepath)

        for page in reader.pages:
            width = float(page.mediabox.width)
            height = float(page.mediabox.height)

            overlay = create_overlay(filename, width, height, font_name, font_size, margin)
            page.merge_page(overlay)
            writer.add_page(page)

    with open(output_pdf, "wb") as f:
        writer.write(f)


def main() -> None:
    """
    Parse command-line arguments and run the PDF merge process.
    """
    parser = argparse.ArgumentParser(
        description=(
            "Merge all PDF files in a directory into a single PDF. "
            "Each page will be annotated with its source filename at the top-right corner. "
            "Japanese filenames are supported via ReportLab CID fonts."
        )
    )

    parser.add_argument("input_dir", help="Directory containing PDF files to be merged")
    parser.add_argument("output_pdf", help="Output PDF file path")

    parser.add_argument(
        "--font",
        default=DEFAULT_JP_FONT,
        help=(
            "Font name for stamping. Default is a Japanese CID font. "
            "Examples: HeiseiKakuGo-W5, HeiseiMin-W3"
        ),
    )
    parser.add_argument("--fontsize", type=int, default=10, help="Font size for the filename stamp (default: 10)")
    parser.add_argument("--margin", type=float, default=20.0, help="Margin from top/right edges (default: 20)")

    args = parser.parse_args()

    merge_pdfs(args.input_dir, args.output_pdf, args.font, args.fontsize, args.margin)


if __name__ == "__main__":
    main()

