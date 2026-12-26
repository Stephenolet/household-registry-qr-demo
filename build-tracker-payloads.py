"""Build DHIS2 Tracker payloads from the registry, and optionally send them.

Dry run (default):  python build-tracker-payloads.py
Send:               python build-tracker-payloads.py --post

The dry run writes one JSON file per batch to outputs/payloads/ for review. Sending needs
DHIS2_BASE_URL and a personal access token in DHIS2_TOKEN (environment or .env), real
UIDs in config/, and is refused while any UID is still a placeholder. Only the attributes
listed in config/attribute-map.csv are sent; names and phone numbers are not mapped in
the demo configuration.
"""

import argparse
import csv
import json
import os
import re
import sys

import pandas as pd

UID = re.compile(r"^[A-Za-z][A-Za-z0-9]{10}$")
APPROVALS = ["cash_approved", "shelter_approved", "nfi_approved", "referral_approved"]


def read_pairs(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["key"]: r["value"] for r in csv.DictReader(fh)}


def read_attributes(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return [(r["registry_column"], r["attribute_uid"]) for r in csv.DictReader(fh)]


def eligible(df):
    dup = df["assessment_id"].duplicated(keep=False) | df["household_id"].duplicated(keep=False)
    approved = df[APPROVALS].eq("Approved").any(axis=1)
    return df[~dup & df["site"].ne("") & df["verification_status"].eq("Verified") & approved]


def build(df, meta, attrs):
    entities = []
    for _, r in df.iterrows():
        org_unit = meta.get(f"org_unit:{r['site']}", "")
        entities.append({
            "trackedEntityType": meta["tracked_entity_type"],
            "orgUnit": org_unit,
            "attributes": [{"attribute": uid, "value": str(r[col])} for col, uid in attrs if str(r[col])],
            "enrollments": [{"program": meta["program"], "orgUnit": org_unit,
                             "enrolledAt": r["review_date"] or meta["default_date"],
                             "occurredAt": r["review_date"] or meta["default_date"]}],
        })
    return entities


def check_uids(meta, attrs):
    bad = [k for k, v in meta.items() if k != "default_date" and not UID.match(v)]
    bad += [col for col, uid in attrs if not UID.match(uid)]
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default="outputs/registry.csv")
    ap.add_argument("--metadata", default="config/metadata.csv")
    ap.add_argument("--attribute-map", default="config/attribute-map.csv")
    ap.add_argument("--out", default="outputs/payloads")
    ap.add_argument("--batch-size", type=int, default=50)
    ap.add_argument("--post", action="store_true")
    args = ap.parse_args()

    meta, attrs = read_pairs(args.metadata), read_attributes(args.attribute_map)
    df = eligible(pd.read_csv(args.registry, dtype=str).fillna(""))
    entities = build(df, meta, attrs)
    os.makedirs(args.out, exist_ok=True)
    batches = [entities[i:i + args.batch_size] for i in range(0, len(entities), args.batch_size)]
    for n, batch in enumerate(batches, start=1):
        with open(os.path.join(args.out, f"batch-{n:03d}.json"), "w", encoding="utf-8") as fh:
            json.dump({"trackedEntities": batch}, fh, indent=1)
    print(f"{len(entities)} households in {len(batches)} batch file(s) under {args.out}/")

    if not args.post:
        print("Dry run only. Review the files, then rerun with --post.")
        return
    bad = check_uids(meta, attrs)
    if bad:
        sys.exit("Refusing to send: these settings are not valid DHIS2 UIDs: " + ", ".join(bad))
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    base, token = os.getenv("DHIS2_BASE_URL", "").rstrip("/"), os.getenv("DHIS2_TOKEN", "")
    if not base or not token:
        sys.exit("Set DHIS2_BASE_URL and DHIS2_TOKEN before sending.")
    import requests

    for n, batch in enumerate(batches, start=1):
        r = requests.post(f"{base}/api/tracker", params={"async": "false", "importStrategy": "CREATE_AND_UPDATE"},
                          headers={"Authorization": f"ApiToken {token}"}, json={"trackedEntities": batch}, timeout=120)
        status = r.json().get("status", r.status_code) if r.headers.get("content-type", "").startswith("application/json") else r.status_code
        print(f"Batch {n}: HTTP {r.status_code}, import status {status}")
        if r.status_code >= 400:
            sys.exit("Stopped after a failed batch. Fix the problem before sending the rest.")


if __name__ == "__main__":
    main()
