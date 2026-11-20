"""Generate and open PDF receipts for committed medicine sales."""
from pathlib import Path
import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from db import conn


SHOP_NAME = "Medicine Shop"
RECEIPT_DIR = Path(__file__).resolve().parent / "receipts"
FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"
FONT_REGULAR = "DejaVuSans"
FONT_BOLD = "DejaVuSans-Bold"
FONT_TAKA = "NotoSansBengali"


def _register_receipt_fonts():
    """Register bundled fonts so the PDF embeds glyphs on any computer."""
    for name, filename in ((FONT_REGULAR, "DejaVuSans.ttf"),
                           (FONT_BOLD, "DejaVuSans-Bold.ttf"),
                           (FONT_TAKA, "NotoSansBengali-Regular.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():
            font_path = FONT_DIR / filename
            if not font_path.is_file():
                raise FileNotFoundError(f"Required receipt font not found: {font_path}")
            pdfmetrics.registerFont(TTFont(name, str(font_path)))
    pdfmetrics.registerFontFamily(FONT_REGULAR, normal=FONT_REGULAR,
                                  bold=FONT_BOLD, italic=FONT_REGULAR,
                                  boldItalic=FONT_BOLD)
    pdfmetrics.registerFontFamily(FONT_TAKA, normal=FONT_TAKA,
                                  bold=FONT_TAKA, italic=FONT_TAKA,
                                  boldItalic=FONT_TAKA)


def _currency(amount, style, bold_amount=False):
    number_font = FONT_BOLD if bold_amount else FONT_REGULAR
    markup = (f'<font name="{FONT_TAKA}">&#x09F3;</font> '
              f'<font name="{number_font}">{amount:,.2f}</font>')
    return Paragraph(markup, style)


def _open_pdf(path):
    if sys.platform.startswith("win"):
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def generate_receipt(sale_id, open_after=True):
    """Fetch saved sale data and write its receipt; caller invokes after commit."""
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""SELECT s.id, s.sale_date, s.total_amount, a.username AS cashier
                          FROM sales s JOIN admins a ON a.id = s.sold_by
                          WHERE s.id = %s""", (sale_id,))
        sale = cursor.fetchone()
        if sale is None:
            raise ValueError(f"Committed sale {sale_id} was not found.")
        cursor.execute("""SELECT m.name AS medicine_name, si.quantity,
                                 si.unit_price, si.subtotal
                          FROM sale_items si JOIN medicines m ON m.id = si.medicine_id
                          WHERE si.sale_id = %s ORDER BY si.id""", (sale_id,))
        items = cursor.fetchall()
    finally:
        cursor.close()

    if not items:
        raise ValueError(f"Sale {sale_id} has no saved items.")

    _register_receipt_fonts()
    RECEIPT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = RECEIPT_DIR / f"receipt_{sale_id}.pdf"
    doc = SimpleDocTemplate(str(output_path), pagesize=A4,
                            rightMargin=18*mm, leftMargin=18*mm,
                            topMargin=18*mm, bottomMargin=18*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ShopTitle", parent=styles["Title"],
                              fontName=FONT_BOLD,
                              textColor=colors.HexColor("#11695F"), spaceAfter=6))
    styles.add(ParagraphStyle(name="ReceiptBody", parent=styles["BodyText"],
                              fontName=FONT_REGULAR,
                              bulletFontName=FONT_REGULAR,
                              leading=16, spaceAfter=4))
    styles.add(ParagraphStyle(name="ReceiptRight", parent=styles["ReceiptBody"],
                              alignment=2))
    styles.add(ParagraphStyle(name="TableHeader", parent=styles["BodyText"],
                              fontName=FONT_BOLD, textColor=colors.white))
    styles.add(ParagraphStyle(name="TableBody", parent=styles["BodyText"],
                              fontName=FONT_REGULAR))
    styles.add(ParagraphStyle(name="TableRight", parent=styles["TableBody"],
                              alignment=2))
    styles.add(ParagraphStyle(name="TotalLabel", parent=styles["BodyText"],
                              fontName=FONT_BOLD, fontSize=13,
                              textColor=colors.HexColor("#11695F")))
    styles.add(ParagraphStyle(name="TotalRight", parent=styles["TotalLabel"],
                              alignment=2))
    styles.add(ParagraphStyle(name="ReceiptFooter", parent=styles["Heading2"],
                              fontName=FONT_BOLD,
                              textColor=styles["Heading2"].textColor))
    story = [Paragraph(SHOP_NAME, styles["ShopTitle"]),
             Paragraph(f"<b>Receipt / Sale ID:</b> {escape(str(sale['id']))}", styles["ReceiptBody"]),
             Paragraph(f"<b>Date and time:</b> {escape(str(sale['sale_date']))}", styles["ReceiptBody"]),
             Paragraph(f"<b>Cashier:</b> {escape(str(sale['cashier']))}", styles["ReceiptBody"]),
             Spacer(1, 8*mm)]

    rows = [[Paragraph(label, styles["TableHeader"])
             for label in ("Medicine", "Qty", "Unit price", "Subtotal")]]
    for item in items:
        rows.append([Paragraph(escape(str(item["medicine_name"])), styles["TableBody"]),
                     Paragraph(escape(str(item["quantity"])), styles["TableRight"]),
                     _currency(item["unit_price"], styles["TableRight"]),
                     _currency(item["subtotal"], styles["TableRight"])])
    table = Table(rows, colWidths=[83*mm, 18*mm, 35*mm, 35*mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#11695F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
        ("FONTNAME", (0, 1), (-1, -1), FONT_REGULAR),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C7C4")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F0F6F5")]),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.extend([table, Spacer(1, 7*mm)])
    total = Table([[Paragraph("Grand total", styles["TotalLabel"]),
                    _currency(sale["total_amount"], styles["TotalRight"], bold_amount=True)]],
                  colWidths=[136*mm, 35*mm])
    total.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), FONT_BOLD),
        ("FONTSIZE", (0, 0), (-1, -1), 13),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#11695F")),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.extend([total, Spacer(1, 14*mm),
                  Paragraph("Thank you for shopping with us!", styles["ReceiptFooter"])])
    doc.build(story)

    if open_after:
        _open_pdf(output_path)
    return output_path


def generate_and_open_receipt(sale_id, parent=None):
    """Keep receipt errors visible but isolated from the already committed sale."""
    try:
        return generate_receipt(sale_id)
    except Exception as error:
        messagebox.showerror(
            "Receipt Error",
            f"Sale {sale_id} was completed, but its PDF receipt could not be generated or opened.\n\n{error}",
            parent=parent,
        )
        return None
