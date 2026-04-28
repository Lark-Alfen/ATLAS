# ─────────────────────────────────────────────
#  ATLAS — Export Writers (PDF / Word / JSON)
#  Updated to include quiz questions.
#  PDF sanitized for Latin-1 encoding.
# ─────────────────────────────────────────────

import json
from fpdf import FPDF
from docx import Document
from config import PDF_OUTPUT_NAME, WORD_OUTPUT_NAME, JSON_OUTPUT_NAME


# ─────────────────────────────────────────────
#  PDF Unicode Sanitizer
# ─────────────────────────────────────────────

def _sanitize_for_pdf(text):
    """
    Replace Unicode characters that FPDF's Latin-1 encoding can't handle.
    Covers all common characters that LLMs love to generate.
    """
    if not text:
        return ""

    replacements = {
        # Dashes
        "\u2014": "-",      # em dash
        "\u2013": "-",      # en dash
        "\u2012": "-",      # figure dash
        "\u2015": "-",      # horizontal bar
        "\u2212": "-",      # minus sign

        # Quotes
        "\u2018": "'",      # left single quote
        "\u2019": "'",      # right single quote
        "\u201a": "'",      # single low quote
        "\u201b": "'",      # single high reversed quote
        "\u201c": '"',      # left double quote
        "\u201d": '"',      # right double quote
        "\u201e": '"',      # double low quote
        "\u201f": '"',      # double high reversed quote
        "\u00ab": '"',      # left-pointing double angle
        "\u00bb": '"',      # right-pointing double angle

        # Dots and bullets
        "\u2026": "...",    # ellipsis
        "\u2022": "-",      # bullet
        "\u2023": "-",      # triangular bullet
        "\u25aa": "-",      # small black square
        "\u25cf": "-",      # black circle
        "\u00b7": "-",      # middle dot
        "\u2027": "-",      # hyphenation point

        # Spaces
        "\u00a0": " ",      # non-breaking space
        "\u200b": "",       # zero-width space
        "\u200c": "",       # zero-width non-joiner
        "\u200d": "",       # zero-width joiner
        "\ufeff": "",       # byte order mark
        "\u2003": " ",      # em space
        "\u2002": " ",      # en space
        "\u2009": " ",      # thin space
        "\u200a": " ",      # hair space
        "\u2007": " ",      # figure space
        "\u202f": " ",      # narrow no-break space

        # Arrows
        "\u2192": "->",     # rightwards arrow
        "\u2190": "<-",     # leftwards arrow
        "\u2194": "<->",    # left right arrow
        "\u21d2": "=>",     # rightwards double arrow
        "\u2193": "v",      # downwards arrow
        "\u2191": "^",      # upwards arrow

        # Math and symbols
        "\u2248": "~",      # almost equal
        "\u2260": "!=",     # not equal
        "\u2264": "<=",     # less than or equal
        "\u2265": ">=",     # greater than or equal
        "\u00d7": "x",      # multiplication sign
        "\u00f7": "/",      # division sign
        "\u221a": "sqrt",   # square root
        "\u00b1": "+/-",    # plus-minus
        "\u221e": "inf",    # infinity
        "\u2211": "sum",    # summation
        "\u2205": "{}",     # empty set
        "\u2208": "in",     # element of
        "\u2209": "not in", # not element of

        # Check marks and crosses
        "\u2713": "[x]",    # check mark
        "\u2714": "[x]",    # heavy check mark
        "\u2715": "[X]",    # multiplication x
        "\u2716": "[X]",    # heavy multiplication x
        "\u2717": "[ ]",    # ballot x
        "\u2718": "[ ]",    # heavy ballot x
        "\u2610": "[ ]",    # ballot box
        "\u2611": "[x]",    # ballot box with check
        "\u2612": "[X]",    # ballot box with x

        # Stars and misc
        "\u2605": "*",      # black star
        "\u2606": "*",      # white star
        "\u00a9": "(c)",    # copyright
        "\u00ae": "(R)",    # registered
        "\u2122": "(TM)",   # trademark
        "\u00b0": " deg",   # degree sign
        "\u20ac": "EUR",    # euro
        "\u00a3": "GBP",    # pound
        "\u00a5": "JPY",    # yen
        "\u20b9": "INR",    # rupee
    }

    for char, replacement in replacements.items():
        text = text.replace(char, replacement)

    # Final safety net — catch anything else that slips through
    text = text.encode("latin-1", errors="replace").decode("latin-1")

    return text


# ─────────────────────────────────────────────
#  PDF Writer
# ─────────────────────────────────────────────

def write_pdf(summary, overview, keypoints, quiz, output_path):
    """Export results to PDF with Latin-1 safe encoding."""
    doc = FPDF()
    doc.add_page()
    doc.set_font("Arial", size=12)

    doc.cell(200, 10, txt=_sanitize_for_pdf("ATLAS - Lecture Analysis"), ln=True, align="C")
    doc.ln(5)

    sections = [
        ("Overall Summary", summary),
        ("Structured Overview", overview),
        ("Key Points", keypoints),
        ("Quiz Questions", quiz),
    ]

    for heading, body in sections:
        if body:
            doc.set_font("Arial", "B", size=12)
            doc.cell(200, 10, txt=_sanitize_for_pdf(heading), ln=True)
            doc.set_font("Arial", size=11)
            doc.multi_cell(0, 8, _sanitize_for_pdf(body))
            doc.ln(5)

    doc.output(output_path)


# ─────────────────────────────────────────────
#  Word Writer
# ─────────────────────────────────────────────

def write_word(summary, overview, keypoints, quiz, output_path):
    """Export results to Word document. Handles Unicode natively."""
    doc = Document()
    doc.add_heading("ATLAS — Lecture Analysis", 0)

    sections = [
        ("Overall Summary", summary),
        ("Structured Overview", overview),
        ("Key Points", keypoints),
        ("Quiz Questions", quiz),
    ]

    for heading, body in sections:
        if body:
            doc.add_heading(heading, level=1)
            doc.add_paragraph(body)

    doc.save(output_path)


# ─────────────────────────────────────────────
#  JSON Writer
# ─────────────────────────────────────────────

def write_json(summary, overview, keypoints, quiz, output_path):
    """Export results to JSON. Handles Unicode natively."""
    payload = {
        "overall_summary": summary,
        "overview": overview,
        "key_points": keypoints,
        "quiz_questions": quiz,
    }
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)


# ─────────────────────────────────────────────
#  Exporter Registry
# ─────────────────────────────────────────────

EXPORTERS = {
    "PDF":  (write_pdf,  PDF_OUTPUT_NAME),
    "WORD": (write_word, WORD_OUTPUT_NAME),
    "JSON": (write_json, JSON_OUTPUT_NAME),
}