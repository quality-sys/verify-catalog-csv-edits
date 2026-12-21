# Three inputs and one decision

Pass the files in this order, then the key header. See [interface.json](interface.json) and [result schema](result.schema.json).

| Input | Requirement |
| --- | --- |
| Original | Complete, flat export. Unique, immutable text ID in one column. |
| Approval | Header `id,field,old,new`. One row per approved cell. For example `0001,price,9.00,8.00` assigns a price by stable ID. An empty new value clears a cell. No duplicate targets, unknown IDs, key edits or unchanged approvals. Old text must match. |
| Candidate | Same headers in the same order. Added, deleted or moved rows are exceptions. Only row movement can be allowed explicitly. |

Each file needs a header and 1–100 data records, at most 100 columns and 8 MiB. A field is subject to Python's CSV field size limit. Use UTF-8 with optional initial BOM, commas, double quotes with doubled interior quotes and fixed record width. No NULs or interior BOMs. IDs and headers must be nonempty, without edge whitespace or control or format characters. Within each file, differing IDs or headers that collide after Unicode NFKC normalization and case folding are ambiguous. Comparisons use exact parsed text. Leading zeros, spaces, embedded newlines and decimal formatting matter. Quoting and record terminators can differ.

| Exit | Status | Meaning |
| --- | --- | --- |
| 0 | MATCH | Every approved replacement is present and other parsed values are unchanged under the selected order rule. |
| 1 | REJECT | A comparable proposal failed. SCHEMA_CHANGED stops cell comparison and matched is null. LOST_ROW, EXTRA_ROW and ROW_MOVED refer to IDs. MISSED means the original value remains, WRONG_VALUE is a different replacement and UNAPPROVED is an unexpected edit. Counts are events, not distinct rows. |
| 2 | UNVERIFIED | See problem.code, file and action. Early exit can leave partial hashes. ROW_LIMIT reports the minimum number seen, not a total. Rerun after correcting the cause. |

The first ten exceptions use one-based CSV record and column numbers. The header is record 1. Quoted multiline fields occupy one record. Check truncated for omissions. The SHA-256 values refer to exact file bytes, including any BOM. Verify against trusted inputs before using a result, especially if files may have changed. The separate --help command prints text and exits 0.

No workbook parsing, partial patches, formula evaluation, live store validation, semantic price checks or proof of who authorized an edit. Keep files and reports local. The checker reads the named files and writes JSON to stdout. It returns counts, positions and file hashes without paths or cell contents. A host agent, shell history or external logging system may retain arguments or results. Only use trusted local paths and authorized runners.
