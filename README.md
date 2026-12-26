# Household Registry and QR Card Workflow, Synthetic Demo

After a vulnerability assessment, households selected for support need a stable ID, a card they can show at distributions, and a record in the case management system. This repository takes a final assessment workbook to a checked household registry, prints QR cards for approved households, and prepares DHIS2 Tracker payloads. Every household in it is fictional.

## Steps

| Step | Script | Output |
| --- | --- | --- |
| 1 | `make-synthetic-assessment.py` | A fictional assessment workbook in `data/` |
| 2 | `prepare-registry.py` | `outputs/registry.csv` with household IDs, QR values and approval columns |
| 3 | Programme staff complete the verification and approval columns | The same file, reviewed |
| 4 | `validate-registry.py` | A list of blocking problems, with exit code 1 if any are found |
| 5 | `make-qr-cards.py` | Print-ready A4 PDF, ten cards per page |
| 6 | `build-tracker-payloads.py` | JSON payloads for the DHIS2 Tracker API, sent only with `--post` |

## Privacy choices

- The QR code holds the household ID only. Names, phone numbers, scores and entitlements are never encoded.
- Cards leave the household head's name off unless `--show-name` is used.
- Cards print only for households that are verified and have at least one support area approved, and that pass every blocking check.
- The DHIS2 attribute map in `config/` sends household ID, site, zone, size, sex of the head, vulnerability category and approvals. It does not map names or phone numbers; add them only if your data protection agreement allows it.

## Household IDs

The default ID joins a site code and a number within the site (`HH-SA-00001`). With `--id-style hash`, the number is replaced by a short hash of the assessment ID, which keeps IDs the same if rows are re-ordered or the registry is rebuilt.

## Checks before printing or sending

Blocking: duplicate assessment or household IDs, a missing household ID, a QR value that differs from the household ID, a household without a site, and an approval recorded before verification. The demo data contain two planted problems (a duplicated assessment ID and a missing site) so the check has something to report.

Reported but not blocking: verified households with nothing approved, and households still pending review.

## Sending to DHIS2

`config/metadata.csv` and `config/attribute-map.csv` hold placeholders for the programme, tracked entity type, organisation units and attributes. The script refuses to send while any of them is not a valid DHIS2 UID. To send, copy `.env.example` to `.env`, add the server address and a personal access token, check the dry-run files in `outputs/payloads/`, then run:

```
python build-tracker-payloads.py --post
```

Records go in batches of 50 with the CREATE_AND_UPDATE strategy, and the run stops at the first failed batch.

## How to run the demo

Python 3.9 or later:

```
pip install -r requirements.txt
python make-synthetic-assessment.py
python prepare-registry.py --demo-review
python validate-registry.py
python make-qr-cards.py
python build-tracker-payloads.py
```

`--demo-review` fills in a fictional review so the later steps have approved households to work with. For real use, leave it off and let programme staff complete the review columns.

## Licence and citation

Released under the MIT License. Citation details are in `CITATION.cff`.
