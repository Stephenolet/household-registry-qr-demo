"""Print QR cards for verified households with at least one approved support area.

Usage:
    python make-qr-cards.py --registry outputs/registry.csv --output outputs/qr-cards.pdf
    python make-qr-cards.py ... --site "Site A"
    python make-qr-cards.py ... --draft          # print a DRAFT mark across every card

Ten cards fit on an A4 page. Each card shows the household ID, site and zone, the support
areas approved, and a QR code holding the household ID only. Names are left off unless
--show-name is given. Households that fail a blocking registry check are skipped.
"""

import argparse
import os

import pandas as pd
import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

APPROVALS = {"cash_approved": "Cash", "shelter_approved": "Shelter", "nfi_approved": "NFI", "referral_approved": "Referral"}
CARD_W, CARD_H = 90 * mm, 52 * mm
MARGIN_X, MARGIN_Y, GAP = 12 * mm, 13 * mm, 6 * mm


def printable(df: pd.DataFrame) -> pd.DataFrame:
    dup = df["assessment_id"].duplicated(keep=False) | df["household_id"].duplicated(keep=False)
    bad = dup | df["site"].eq("") | df["qr_value"].ne(df["household_id"])
    approved = df[list(APPROVALS)].eq("Approved").any(axis=1)
    skipped = int((bad & approved & df["verification_status"].eq("Verified")).sum())
    if skipped:
        print(f"Skipped {skipped} approved household(s) that fail a registry check; run validate-registry.py")
    return df[~bad & approved & df["verification_status"].eq("Verified")]


def qr_reader(value: str) -> ImageReader:
    img = qrcode.make(value, box_size=6, border=1, error_correction=qrcode.constants.ERROR_CORRECT_M)
    return ImageReader(img.get_image() if hasattr(img, "get_image") else img)


def draw_card(c, x, y, row, show_name, draft):
    c.setStrokeColor(colors.HexColor("#176b67"))
    c.setLineWidth(1)
    c.roundRect(x, y, CARD_W, CARD_H, 3 * mm)
    c.drawImage(qr_reader(row["qr_value"]), x + 4 * mm, y + 6 * mm, 40 * mm, 40 * mm)
    tx = x + 48 * mm
    c.setFillColor(colors.HexColor("#1f2933"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(tx, y + CARD_H - 10 * mm, row["household_id"])
    c.setFont("Helvetica", 8.5)
    lines = [row["site"], row["zone"]]
    if show_name:
        lines.append(row["household_head"])
    support = [v for k, v in APPROVALS.items() if row[k] == "Approved"]
    lines.append("Support: " + ", ".join(support[:2]) + ("," if len(support) > 2 else ""))
    if len(support) > 2:
        lines.append("    " + ", ".join(support[2:]))
    for i, line in enumerate(lines):
        c.drawString(tx, y + CARD_H - (17 + 5.5 * i) * mm, line[:30])
    c.setFont("Helvetica", 6.5)
    c.setFillColor(colors.HexColor("#687684"))
    c.drawString(tx, y + 5 * mm, "Synthetic demo card")
    if draft:
        c.saveState()
        c.setFillColor(colors.Color(0.8, 0.1, 0.1, alpha=0.25))
        c.setFont("Helvetica-Bold", 30)
        c.translate(x + CARD_W / 2, y + CARD_H / 2)
        c.rotate(20)
        c.drawCentredString(0, -10, "DRAFT")
        c.restoreState()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default="outputs/registry.csv")
    ap.add_argument("--output", default="outputs/qr-cards.pdf")
    ap.add_argument("--site")
    ap.add_argument("--show-name", action="store_true")
    ap.add_argument("--draft", action="store_true")
    args = ap.parse_args()

    df = printable(pd.read_csv(args.registry, dtype=str).fillna(""))
    if args.site:
        df = df[df["site"] == args.site]
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    c = canvas.Canvas(args.output, pagesize=A4)
    c.setTitle("Household QR cards (synthetic demo)")
    _, page_h = A4
    per_page = 10
    for n, (_, row) in enumerate(df.iterrows()):
        if n and n % per_page == 0:
            c.showPage()
        slot = n % per_page
        col, line = slot % 2, slot // 2
        x = MARGIN_X + col * (CARD_W + GAP)
        y = page_h - MARGIN_Y - (line + 1) * CARD_H - line * GAP / 2
        draw_card(c, x, y, row, args.show_name, args.draft)
    c.save()
    print(f"{len(df)} cards written to {args.output}")


if __name__ == "__main__":
    main()
