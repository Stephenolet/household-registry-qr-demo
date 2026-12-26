"""Turn the assessment workbook into a household registry with IDs, QR values and approval columns.

Usage:
    python prepare-registry.py --input data/assessment-workbook.xlsx --output outputs/registry.csv
    python prepare-registry.py ... --id-style hash
    python prepare-registry.py ... --demo-review     # fills in a fictional review so the next steps have data

Household IDs are made of a site code and a number (HH-SA-00001), or a short hash of the
assessment ID with --id-style hash, which keeps IDs stable if rows are re-ordered. The QR
value is the household ID and nothing else: no name, phone, score or entitlement.
Verification and approval start as Pending and are meant to be filled in by programme staff.
"""

import argparse
import hashlib
import os
import random

import pandas as pd

DECISIONS = ["verification_status", "cash_approved", "shelter_approved", "nfi_approved", "referral_approved"]


def site_code(site: str) -> str:
    words = [w for w in str(site).split() if w]
    return "".join(w[0] for w in words).upper()[:3] or "XX"


def build(input_path: str, id_style: str) -> pd.DataFrame:
    df = pd.read_excel(input_path, sheet_name="Master Households", dtype=str).fillna("")
    df["site_code"] = df["site"].map(lambda s: site_code(s) if s else "XX")
    if id_style == "hash":
        df["household_id"] = [f"HH-{c}-{hashlib.sha256(a.encode()).hexdigest()[:8].upper()}"
                              for c, a in zip(df["site_code"], df["assessment_id"])]
    else:
        df["seq"] = df.groupby("site_code").cumcount() + 1
        df["household_id"] = [f"HH-{c}-{n:05d}" for c, n in zip(df["site_code"], df["seq"])]
        df = df.drop(columns="seq")
    df["qr_value"] = df["household_id"]
    for col in DECISIONS:
        df[col] = "Pending"
    df["reviewed_by"] = ""
    df["review_date"] = ""
    return df


def demo_review(df: pd.DataFrame) -> pd.DataFrame:
    rng = random.Random(7)
    for i in df.index:
        if rng.random() < 0.85:
            df.at[i, "verification_status"] = "Verified"
            df.at[i, "reviewed_by"] = "Reviewer 01"
            df.at[i, "review_date"] = "2026-02-10"
            for col, rec in [("cash_approved", "recommended_cash"), ("shelter_approved", "recommended_shelter"),
                             ("nfi_approved", "recommended_nfi"), ("referral_approved", "recommended_referral")]:
                df.at[i, col] = "Approved" if df.at[i, rec] == "Yes" else "Not approved"
        elif rng.random() < 0.5:
            df.at[i, "verification_status"] = "Not verified"
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/assessment-workbook.xlsx")
    ap.add_argument("--output", default="outputs/registry.csv")
    ap.add_argument("--id-style", choices=["sequential", "hash"], default="sequential")
    ap.add_argument("--demo-review", action="store_true")
    args = ap.parse_args()
    df = build(args.input, args.id_style)
    if args.demo_review:
        df = demo_review(df)
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f"Registry written to {args.output} ({len(df)} households)")


if __name__ == "__main__":
    main()
