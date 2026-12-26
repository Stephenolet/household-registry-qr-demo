"""Check the registry before printing cards or sending anything to DHIS2.

Usage: python validate-registry.py --registry outputs/registry.csv

Exits with code 1 when a blocking problem is found (duplicate or missing IDs, a QR value
that is not the household ID, a household with no site, or an approval without verification).
"""

import argparse
import sys

import pandas as pd

APPROVALS = ["cash_approved", "shelter_approved", "nfi_approved", "referral_approved"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default="outputs/registry.csv")
    args = ap.parse_args()
    df = pd.read_csv(args.registry, dtype=str).fillna("")

    approved_any = df[APPROVALS].eq("Approved").any(axis=1)
    checks = [
        ("Duplicate assessment IDs", df["assessment_id"].duplicated(keep=False), True),
        ("Duplicate household IDs", df["household_id"].duplicated(keep=False), True),
        ("Missing household ID", df["household_id"].eq(""), True),
        ("QR value differs from household ID", df["qr_value"].ne(df["household_id"]), True),
        ("Missing site", df["site"].eq(""), True),
        ("Approved but not verified", approved_any & df["verification_status"].ne("Verified"), True),
        ("Verified but no support approved", df["verification_status"].eq("Verified") & ~approved_any, False),
        ("Still pending review", df["verification_status"].eq("Pending"), False),
    ]
    blocking = 0
    print(f"{'Check':45} Rows  Blocking")
    for label, mask, blocks in checks:
        n = int(mask.sum())
        print(f"{label:45} {n:4}  {'yes' if blocks and n else ''}")
        if blocks and n:
            blocking += n
            print("   " + ", ".join(df.loc[mask, "assessment_id"].head(10)))
    bad = (df["assessment_id"].duplicated(keep=False) | df["household_id"].duplicated(keep=False)
           | df["site"].eq("") | df["qr_value"].ne(df["household_id"]))
    ready = df["verification_status"].eq("Verified") & approved_any
    print(f"\nCards ready to print: {int((ready & ~bad).sum())} ({int((ready & bad).sum())} more once the blocking rows are fixed)")
    sys.exit(1 if blocking else 0)


if __name__ == "__main__":
    main()
