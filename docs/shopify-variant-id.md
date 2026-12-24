# Keep the variant ID when exporting Shopify prices for a CSV review

A product handle can cover several variants. A SKU can be missing, shared or the very field you’re changing. If a price list loses its stable key, stop before asking an agent to edit it.

In [Shopify’s bulk example query](https://github.com/Shopify/cli-graphql-examples/blob/eacbd2a63b4e2af313e134aae1c86351eb3a8483/scripts/gql/ExportProductsVariants.graphql) the variant has an ID. The [example CSV step](https://github.com/Shopify/cli-graphql-examples/blob/eacbd2a63b4e2af313e134aae1c86351eb3a8483/scripts/export-products-csv.sh) leaves that ID out. Keep the ID from the original variant record. If you have only the six-column CSV, get a new authorized export. Do not infer IDs from order, title or SKU.

## A local rehearsal with two identical SKUs

Try this Python 3 example in a private scratch directory. It uses invented records shaped like the product and variant lines from that query. No store, sign-in or network access is involved. It creates a new folder and refuses to replace one. This is an audit table, not a Shopify import format.

```python
from pathlib import Path
import csv, json, re

lines = [
    '{"id":"gid://shopify/Product/8","handle":"bag"}',
    '{"id":"gid://shopify/ProductVariant/401","sku":"BAG","price":"29.00","__parentId":"gid://shopify/Product/8"}',
    '{"id":"gid://shopify/ProductVariant/402","sku":"BAG","price":"29.00","__parentId":"gid://shopify/Product/8"}',
]
def review_rows(lines):
    rows = [["variant_id", "sku", "price"]]
    seen = set()
    for line in lines:
        obj = json.loads(line)
        key = obj.get("id")
        if isinstance(key, str) and re.fullmatch(r"gid://shopify/Product/[0-9]+", key) and "__parentId" not in obj:
            continue
        if not isinstance(key, str) or not re.fullmatch(r"gid://shopify/ProductVariant/[0-9]+", key) or key in seen:
            raise ValueError("Missing, unexpected or duplicate variant ID")
        if not re.fullmatch(r"gid://shopify/Product/[0-9]+", obj.get("__parentId") or ""):
            raise ValueError("Expected a product parent")
        if not isinstance(obj["price"], str) or not isinstance(obj["sku"], str):
            raise ValueError("Use unmodified text for both fields")
        seen.add(key)
        rows.append([key, obj["sku"], obj["price"]])
    if not seen:
        raise ValueError("No variants")
    return rows

folder = Path("price-review")
folder.mkdir()
def save(name, rows):
    with (folder / name).open("x", newline="", encoding="utf-8") as out:
        csv.writer(out).writerows(rows)

before = review_rows(lines)
save("before.csv", before)
save("approval.csv", [
    ["id", "field", "old", "new"],
    ["gid://shopify/ProductVariant/401", "price", "29.00", "24.00"],
    ["gid://shopify/ProductVariant/402", "price", "29.00", "34.00"],
])
for name, first, second in [("wrong.csv", "34.00", "24.00"), ("right.csv", "24.00", "34.00")]:
    save(name, [before[0], before[1][:2] + [first], before[2][:2] + [second]])
```

Run the snippet from the root of a reviewed [Catalog Edit Check Free checkout](https://github.com/quality-sys/verify-catalog-csv-edits). Then run each command separately.

```sh
python -I -B -S skills/verify-catalog-csv-edits/scripts/catalog_check.py price-review/before.csv price-review/approval.csv price-review/wrong.csv variant_id
python -I -B -S skills/verify-catalog-csv-edits/scripts/catalog_check.py price-review/before.csv price-review/approval.csv price-review/right.csv variant_id
```

Both totals are $58. The first result should be REJECT with two WRONG_VALUE exceptions. The second should be MATCH. Using sku as the key instead gives UNVERIFIED because BAG is duplicated.

## Before using an agent on real work

Keep the complete original and independent approval plan outside the editing agent’s write access. Verify export completion and reconcile row counts with a trusted source. A partial export can omit the same rows from both files. This example covers only ID, SKU and price. Preserve and check every other field that might change before relying on a fuller export. Keep amounts as exact text and keep currency and market fixed. Do not open untrusted values as spreadsheet formulas.

Use the local checker after editing and before a separate operator review. Require exit 0, MATCH, all approvals satisfied, no exceptions and hashes matching the intended inputs. Stop on anything else. Never upload this review table or treat a pass as authority to change a store.

If you already have a complete approved target, a keyed text comparison may suffice. Free covers up to 100 rows per input. For larger complete files, check the [edition limits and license](../README.md#does-any-file-exceed-100-rows) before choosing a tool. Avoid splitting files to obtain a pass.

We publish the free checker and an optional $29 one-time Standard edition. This AI-assisted rehearsal uses synthetic records. No live Shopify import, endorsement or integration is implied.
