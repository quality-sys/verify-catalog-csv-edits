# How to verify a partial supplier cost update without changing another supplier's prices

North sends two new unit costs. Both updates land on the right products, but a third cost changes too. Why? North and South both use SKU `014`, and the spreadsheet matched on SKU alone.

Check only the two requested rows and the mistake passes. Here’s how to verify the entire catalog against the two approved changes, including the prices that should stay untouched.

I publish Catalog Edit Check. This synthetic exercise works by inspection, with a short Python check or with the free CLI. AI assisted with the example, text and software. No merchant records or live store are involved.

## 1. Match by supplier and SKU, then approve each cost change by variant ID

A [merchant discussion about supplier costs](https://community.shopify.com/t/how-do-you-update-prices-when-your-suppliers-costs-change/743207) and [cobby's partial price list guide](https://docs.cobby.io/how-to/prices/update-prices-with-xlookup) describe the matching problem. Here we check the **finished export** after the lookup.

[Get the synthetic CSV files and recorded JSON results](Supplier-cost-review.zip?raw=true). Extract the ZIP into its own folder. Keep IDs and codes as text. All costs in this example are for the same unit, currency, tax treatment and effective date. Resolve those questions before comparing values.

North's partial feed, `supplier.csv`, says to use 8.40 for code 014 and 6.30 for 085. The merchant has four variants.

| Variant ID | Supplier | Code | Old cost | Approved cost | Candidate cost | Retail stays |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 0007 | North | 014 | 8.00 | 8.40 | 8.40 | 14.00 |
| **0021** | **South** | **014** | **8.00** | **8.00** | **8.40** | **14.00** |
| 0042 | North | 085 | 6.00 | 6.30 | 6.30 | 11.00 |
| 0088 | North | 111 | 5.00 | 5.00 | 5.00 | 9.00 |

Match the pair **(supplier, supplier SKU)** to the merchant's stable variant ID. Stop for duplicate pairs, unmatched feed entries or ambiguous mappings. Here North/014 resolves to 0007 alone. South/014 is out of scope. North/111 is also out of scope because North sent no update for it. Absence from a partial list never authorizes clearing the old value.

Before an editor produces the candidate, the merchant approves exactly these cells in `approval.csv` from the trusted original and the reviewed mapping.

```csv
id,field,old,new
0007,cost,8.00,8.40
0042,cost,6.00,6.30
```

The plan is short. Both catalog files must still contain **all four rows and all five fields**. Never derive approval from the edited file. An accurate history of edits could faithfully document the very mistake you want to catch.

## 2. Check every catalog row with free Python

With four rows you can check by eye. Confirm the two old values, the two replacements, every other cell, the headers and the IDs. Only the costs of 0007 and 0042 may differ. The wrong file overstates the cost of South’s item by 0.40 per unit. Its amount is plausible. Its target is wrong.

For a repeatable answer on this fixture, open Python 3 in the extracted folder and run this snippet. It builds the expected table from the original and the two independently reviewed decisions above, then compares all parsed fields. It deliberately requires the original order.

```python
import csv
from pathlib import Path

def rows(name):
    with Path(name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f, strict=True))

expected = rows("before.csv")
if expected[0] != ["variant_id", "supplier", "supplier_sku", "cost", "retail"]:
    raise ValueError("Unexpected header")
if [r[0] for r in expected[1:]] != ["0007", "0021", "0042", "0088"]:
    raise ValueError("Unexpected variant or order")
for pos, old, new in [(1, "8.00", "8.40"), (3, "6.00", "6.30")]:
    if expected[pos][3] != old:
        raise ValueError("Recheck the original cost before continuing")
    expected[pos][3] = new
for name in ("wrong-supplier.csv", "correct.csv"):
    print(name, rows(name) == expected)
```

Expect `False` then `True`. This small check is sufficient for these known rows. It hardcodes the decisions and does not validate an arbitrary supplier mapping. For a new job, a tested process that independently constructs and compares the complete expected export can do the same job. A keyed diff alone is enough if you only need to see changes.

## 3. Find unapproved price changes with the free CLI or a local agent

When the approval list changes with each delivery, use the same rule with a fresh plan. Download and inspect [the exact Free revision used here](https://github.com/quality-sys/verify-catalog-csv-edits/tree/c9e89a5ae52dafbdf880f4e09f8eb7cb48d1fd12). Extract the repository and put the synthetic CSV files in its root. Run each command separately from that root with Python 3.9 or later. The first command intentionally exits 1.

```sh
python -I -B -S skills/verify-catalog-csv-edits/scripts/catalog_check.py before.csv approval.csv wrong-supplier.csv variant_id
python -I -B -S skills/verify-catalog-csv-edits/scripts/catalog_check.py before.csv approval.csv correct.csv variant_id
```

The first result includes these fields. In `results.json` the full receipt is under `cases.wrong-supplier.result`.

```json
{"status":"REJECT","approved":2,"matched":2,"counts":{"UNAPPROVED":1}}
```

Record 3, column 4 points to South's cost. Positions start at one and include the header. The second result is `MATCH` with no exceptions. Do not accept a file just because `matched` equals `approved`.

| Try this third input | What the Free checker found |
| --- | --- |
| wrong-supplier.csv | Both approvals matched. One extra cost changed. |
| retail-drift.csv | An unapproved retail price changed even though the costs are correct. |
| missing-cost.csv | One authorized update was missed. |
| wrong-target.csv | One missed edit and one unapproved edit. The cost total still agrees. |
| only-matches.csv | Two rows lost and one moved. The partial list cannot stand in for the full export. |
| correct.csv | Both matched, no exceptions. |
| correct.csv with **stale-plan.csv** as the second input | Exit 2, STALE_APPROVAL. Reconcile the old cost before retrying. |

A useful review instruction for an authorized agent is “Keep all files local. Compare the complete candidate with the trusted original and the independently approved plan by variant_id. Check the input hashes against trusted copies. Report status, matched count and exceptions. Hold on missing or invalid results, stale inputs, nonzero exit or any discrepancy. Leave the files and store unchanged.”

A match only covers the parsed CSV values and the chosen ordering rule. It cannot authenticate the approver, validate the supplier's terms, predict a store import or grant permission to publish. Decimal strings like `8.4` and `8.40` differ. Keep real files, hashes and receipts private.

## When a larger catalog needs more capacity

Free covers this entire exercise. Each of the three files must fit 100 data rows, 100 columns and 8 MiB. The [input rules](https://github.com/quality-sys/verify-catalog-csv-edits/blob/main/skills/verify-catalog-csv-edits/references/contract.md) include further format and field limits.

[Standard](https://keepsakeshuffle.itch.io/catalog-edit-check) is optional at US$29 once for one operator and private agents under their control. It checks the same decisions on larger files. Each file must fit 25,000 data rows, 500,000 data cells, 100 columns and 8 MiB together. A 20,000-row export with 26 columns exceeds the cell cap. Check the plan size too. Use its own CLI contract and self-test after an authorized purchase. Neither edition imports data, fixes a bad join or provides a hosted service.
