"""Write a fictional vulnerability assessment workbook to data/assessment-workbook.xlsx.

The sheet "Master Households" holds one row per assessed household, the way a final
analysis workbook usually does. Names come from random syllables and phone numbers use
the unassigned country code 999.
"""

import os
import random

import pandas as pd

rng = random.Random(31)
SYL = ["ka", "lo", "mi", "na", "be", "ri", "to", "sa", "du", "ne", "ra", "go", "li", "ma", "te", "ju"]


def word():
    return "".join(rng.choice(SYL) for _ in range(rng.choice([2, 3]))).capitalize()


def main():
    rows = []
    sites = {"Site A": "SA", "Site B": "SB", "Site C": "SC"}
    for i in range(1, 181):
        site = rng.choice(list(sites))
        score = rng.randint(4, 29)
        category = "High" if score >= 20 else "Medium" if score >= 12 else "Low"
        rows.append({
            "assessment_id": f"VA-{i:05d}",
            "site": site,
            "zone": f"Zone {rng.randint(1, 5)}",
            "household_head": f"{word()} {word()}",
            "head_sex": rng.choice(["Female", "Male"]),
            "household_size": rng.randint(1, 12),
            "phone": "+999 7" + "".join(rng.choice("0123456789") for _ in range(8)),
            "vulnerability_score": score,
            "vulnerability_category": category,
            "recommended_cash": "Yes" if category != "Low" else "No",
            "recommended_shelter": "Yes" if rng.random() < 0.3 else "No",
            "recommended_nfi": "Yes" if rng.random() < 0.4 else "No",
            "recommended_referral": "Yes" if rng.random() < 0.2 else "No",
        })
    df = pd.DataFrame(rows)
    df.loc[17, "assessment_id"] = df.loc[16, "assessment_id"]  # a duplicate row for the checks to find
    df.loc[40, "site"] = ""                                       # a household with no site
    os.makedirs("data", exist_ok=True)
    with pd.ExcelWriter("data/assessment-workbook.xlsx", engine="openpyxl") as w:
        pd.DataFrame({"note": ["Fictional data for the household registry demo"]}).to_excel(w, sheet_name="About", index=False)
        df.to_excel(w, sheet_name="Master Households", index=False)
    print(f"Wrote data/assessment-workbook.xlsx ({len(df)} households)")


if __name__ == "__main__":
    main()
