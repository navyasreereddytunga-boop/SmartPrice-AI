"""
exporter.py — Generate CSV and PDF reports for tracked products.
"""

import io
import csv
from datetime import datetime


def export_products_csv(products: list[dict], history_map: dict = None) -> bytes:
    """Generate CSV of all tracked products."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Nickname", "Platform", "URL", "Current Price (₹)",
        "Target Price (₹)", "Lowest Price (₹)", "Highest Price (₹)",
        "Rating", "Availability", "Added At", "Last Checked"
    ])

    for p in products:
        hist = history_map.get(p["id"], []) if history_map else []
        prices = [h["price"] for h in hist]

        writer.writerow([
            p.get("nickname", ""),
            p.get("platform", ""),
            p.get("url", ""),
            p.get("current_price", "N/A"),
            p.get("target_price", ""),
            min(prices) if prices else "N/A",
            max(prices) if prices else "N/A",
            p.get("rating", "N/A"),
            p.get("availability", "N/A"),
            p.get("added_at", ""),
            p.get("last_checked", ""),
        ])

    return output.getvalue().encode("utf-8")


def export_price_history_csv(product: dict, history: list[dict]) -> bytes:
    """Generate CSV of price history for a single product."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["Product", product.get("nickname", ""), "", ""])
    writer.writerow(["URL", product.get("url", ""), "", ""])
    writer.writerow([])
    writer.writerow(["Date", "Price (₹)", "vs Target", "vs Previous"])

    target = product.get("target_price", 0)
    prev_price = None

    for record in history:
        price = record["price"]
        vs_target = "✓ Below" if price <= target else "✗ Above"
        vs_prev = ""
        if prev_price is not None:
            diff = price - prev_price
            vs_prev = f"{'↑' if diff > 0 else '↓'} ₹{abs(diff):.0f}"
        writer.writerow([record["scraped_at"], price, vs_target, vs_prev])
        prev_price = price

    return output.getvalue().encode("utf-8")


def export_pdf_report(products: list[dict], history_map: dict, username: str) -> bytes:
    """Generate a professional PDF report."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph,
            Spacer, HRFlowable
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            rightMargin=2*cm, leftMargin=2*cm,
            topMargin=2*cm, bottomMargin=2*cm
        )

        styles = getSampleStyleSheet()
        story = []

        # Title
        title_style = ParagraphStyle(
            "Title", parent=styles["Title"],
            fontSize=24, textColor=colors.HexColor("#FF6B35"),
            spaceAfter=4, alignment=TA_CENTER
        )
        story.append(Paragraph("SmartPrice AI — Price Report", title_style))

        sub_style = ParagraphStyle(
            "Sub", parent=styles["Normal"],
            fontSize=11, textColor=colors.grey,
            spaceAfter=12, alignment=TA_CENTER
        )
        story.append(Paragraph(
            f"Generated for: {username} | {datetime.now().strftime('%d %b %Y, %I:%M %p')}",
            sub_style
        ))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#FF6B35")))
        story.append(Spacer(1, 0.4*cm))

        # Products table
        heading_style = ParagraphStyle(
            "H2", parent=styles["Heading2"],
            fontSize=14, textColor=colors.HexColor("#333333"), spaceAfter=8
        )
        story.append(Paragraph("Tracked Products Summary", heading_style))

        table_data = [[
            "Product", "Platform", "Current ₹", "Target ₹",
            "Lowest ₹", "Highest ₹", "Status"
        ]]

        for p in products:
            hist = history_map.get(p["id"], [])
            prices = [h["price"] for h in hist]
            curr = p.get("current_price") or 0
            target = p.get("target_price") or 0
            status = "✓ Target Met" if curr <= target else "Tracking"

            table_data.append([
                p.get("nickname", "")[:25],
                p.get("platform", ""),
                f"₹{curr:,.0f}" if curr else "N/A",
                f"₹{target:,.0f}",
                f"₹{min(prices):,.0f}" if prices else "N/A",
                f"₹{max(prices):,.0f}" if prices else "N/A",
                status,
            ])

        col_widths = [4*cm, 2*cm, 2*cm, 2*cm, 2*cm, 2*cm, 2.5*cm]
        tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#FF6B35")),
            ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, 0), 9),
            ("FONTSIZE",   (0, 1), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FFF8F5")]),
            ("GRID",       (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
            ("ALIGN",      (2, 0), (-1, -1), "RIGHT"),
            ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 0.5*cm))

        # Price history per product
        for p in products:
            hist = history_map.get(p["id"], [])
            if not hist:
                continue

            story.append(Paragraph(f"Price History: {p['nickname']}", heading_style))

            ph_data = [["Date & Time", "Price (₹)", "vs Target"]]
            target = p.get("target_price", 0)
            for record in hist[-20:]:  # last 20 records
                price = record["price"]
                vs_t = "✓ Below target" if price <= target else "Above target"
                ph_data.append([record["scraped_at"][:16], f"₹{price:,.0f}", vs_t])

            ph_tbl = Table(ph_data, colWidths=[6*cm, 4*cm, 4*cm], repeatRows=1)
            ph_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#333333")),
                ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
                ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE",   (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9F9F9")]),
                ("GRID",       (0, 0), (-1, -1), 0.5, colors.HexColor("#EEEEEE")),
                ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(ph_tbl)
            story.append(Spacer(1, 0.4*cm))

        # Footer note
        footer_style = ParagraphStyle(
            "Footer", parent=styles["Normal"],
            fontSize=8, textColor=colors.grey, alignment=TA_CENTER
        )
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(
            "SmartPrice AI — Automated E-Commerce Price Tracker | Prices may vary.",
            footer_style
        ))

        doc.build(story)
        return buffer.getvalue()

    except ImportError:
        # Fallback: simple text-based PDF using only stdlib
        return b"PDF generation requires reportlab. Install it via: pip install reportlab"
