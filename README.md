# Verify catalog CSV edits before import

**Two prices can be swapped and the total still balances.** Check a proposed catalog export against the exact changes someone approved. This local Python tool catches missed changes, edits to the wrong variants and changes outside the plan. It works as a CLI or a single agent skill.

| Synthetic variant | Original price | Approved | Proposed | Result |
| --- | ---: | ---: | ---: | --- |
| 0001 | 9.00 | 8.00 | 10.00 | Wrong price |
| 0002 | 9.00 | 10.00 | 8.00 | Wrong price |
| 0003 | 7.50 | 7.50 | 7.50 | Stock also changed from 16 to 61 without approval |

The proposed SKU change for 0003 was correct. Only one of three approved edits matched. [See all four CSVs](skills/verify-catalog-csv-edits/examples).

## Try the two outcomes

Use Python 3.9+ with the standard library. Tested on Python 3.14.2. Download and extract the repository ZIP or clone it. Review the source. From the repository root run the following commands separately. On Windows, `py -3` can replace `python`.

```sh
cd skills/verify-catalog-csv-edits
python -I -B -S scripts/self_test.py
python -I -B -S scripts/catalog_check.py examples/before.csv examples/approval.csv examples/swapped.csv variant_id
python -I -B -S scripts/catalog_check.py examples/before.csv examples/approval.csv examples/correct.csv variant_id
```

The self-test needs a writable copy for temporary synthetic files. The swapped example intentionally exits **1** with `REJECT` and counts `{"UNAPPROVED":1,"WRONG_VALUE":2}`. The correct example exits **0** with `MATCH`, three matched changes and no exceptions. Exit **2** means `UNVERIFIED`. Hold the file for review.

## Use with an agent

Copy the complete [skill folder](skills/verify-catalog-csv-edits) into your project's `.agents/skills/verify-catalog-csv-edits` for Codex or `.claude/skills/verify-catalog-csv-edits` for Claude Code. Preserve its contents and license. Reopen the project if necessary. No package manager is needed.

For a genuine installation via the optional Skills CLI, replace OWNER with the GitHub owner of this repository and run `npx skills add OWNER/verify-catalog-csv-edits --skill verify-catalog-csv-edits` from the intended project. Review the selected target. The installer uses the network and collects anonymous installation telemetry by default. Set `DISABLE_TELEMETRY=1` in its environment to opt out. The checker itself stays offline.

### Example request

> Use verify-catalog-csv-edits to verify proposed.csv against original.csv and the separately approved changes.csv. The fixed key is variant_id. Report any unexpected edits. Leave the files unchanged.

For a script or CI job, use the [command contract](skills/verify-catalog-csv-edits/references/interface.json) and [JSON result schema](skills/verify-catalog-csv-edits/references/result.schema.json). Pass the original, approval, proposed export and immutable key in that order. The approval header is `id,field,old,new` with one exact text change per target. For example, `0001,price,9.00,8.00`. Keep leading zeros. Never infer the approval from the proposed export.

Free for actual checks of up to **100 data rows in each file**, including the approval list. Maximum 100 columns and 8 MiB per file. [Input rules, exceptions and limits](skills/verify-catalog-csv-edits/references/contract.md). This tests exact values in complete flat exports. It cannot decide if the approved prices are commercially correct, authenticate an approver or authorize publishing. Use a keyed diff for two files without an independent plan.

## Privacy and feedback

The checker reads the local inputs, writes a JSON receipt to stdout and makes no network requests. No API key, telemetry, spreadsheet app or store access. Hashes and positions can still be sensitive. Keep logs private and review the privacy settings of any agent or installer.

A **proposed $29 one-time Standard edition** would run the same checks on up to 25,000 rows and 500,000 data cells per file, still capped at 100 columns and 8 MiB. It is **not available for purchase**. To express nonbinding interest, choose **Issues → New issue → Larger catalog interest**. For troubleshooting use **Technical help or feature request**. **Report a local run** is optional. Issues and usernames are public. Never post customer information, catalog data, receipts or hashes. Agents need operator authorization to post anything.

[Free edition license](LICENSE.txt) permits local business use and agents under your control. Source available with limits on redistribution and hosting. Created by KeepsakeShuffle with AI assistance.
