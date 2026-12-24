"""Catalog Edit Check 1.0. Read only. Local CSV acceptance tests for exact edits.
Copyright 2026 KeepsakeShuffle. See ../LICENSE.txt for terms. AI-assisted.
"""
import csv
import hashlib
import io
import json
import sys
import unicodedata
from pathlib import Path

EDITION = "Free"
MAX_ROWS = 100
MAX_BYTES = 8 * 1024 * 1024
MAX_FIELDS = 500000
MAX_COLUMNS = 100
EXAMPLES = 10


class Hold(Exception):
    def __init__(self, code, where, **positions):
        self.problem = dict(code=code, file=where, **positions)


def canonical(s):
    return unicodedata.normalize("NFKC", s).casefold()


def clear_label(s):
    return s == s.strip() and s and not any(
        unicodedata.category(c) in {"Cf", "Cc"} for c in s)


def parse(path, role, key, hashes):
    path = Path(path)
    if not path.is_file():
        raise Hold("NOT_FILE", role)
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise Hold("BYTE_LIMIT", role)
    hashes[role] = hashlib.sha256(data).hexdigest()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Hold("UTF8", role) from None
    if "\x00" in text or "\ufeff" in text:
        raise Hold("CONTROL", role)
    # csv.reader accepts bare quotes inside an unquoted field. Refuse those too.
    fields = 1
    start, quoted, escaped = True, False, False
    for c in text:
        if quoted:
            if c == '"':
                quoted, escaped = False, True
        elif c == '"' and (start or escaped):
            start, quoted, escaped = False, True, False
        elif c in ",\r\n":
            fields = fields + 1 if c == "," else 1
            if fields > MAX_COLUMNS:
                raise Hold("COLUMN_LIMIT", role)
            start, escaped = True, False
        elif escaped or c == '"':
            raise Hold("QUOTING", role)
        else:
            start = False
    if quoted:
        raise Hold("QUOTING", role)
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    columns = next(reader, [])
    n = len(columns)
    if not 1 <= n <= MAX_COLUMNS or not all(map(clear_label, columns)) or len(
            set(map(canonical, columns))) != n:
        raise Hold("HEADERS", role)
    if role == "approval":
        if columns != ["id", "field", "old", "new"]:
            raise Hold("PLAN_HEADER", role)
        index = 0
    else:
        if key not in columns:
            raise Hold("KEY_MISSING", role)
        index = columns.index(key)
    rows, identity = {}, {}
    for record, row in enumerate(reader, 2):
        if len(row) != n:
            raise Hold("ROW_WIDTH", role, record=record)
        if record - 1 > MAX_ROWS:
            raise Hold("ROW_LIMIT", role, record=record, limit=MAX_ROWS,
                       minimum_rows=record - 1,
                       action="Hold this batch. Use a full-file check that supports its size. See the README for limits and options.",
                       proposed_edition={"name": "Standard", "available": True,
                                         "proposed_usd_once": 29, "max_rows": 25000,
                                         "max_cells": 500000, "max_columns": 100,
                                         "max_bytes": MAX_BYTES, "same_checks": True})
        if n * (record - 1) > MAX_FIELDS:
            raise Hold("ROW_OR_CELL_LIMIT", role, record=record)
        ident = row[index]
        if not clear_label(ident):
            raise Hold("UNCLEAR_ID", role, record=record)
        previous = identity.setdefault(canonical(ident), ident)
        if previous != ident:
            raise Hold("AMBIGUOUS_ID", role, record=record)
        ref = (ident, row[1]) if role == "approval" else ident
        if ref in rows:
            raise Hold("DUPLICATE", role, record=record, first=rows[ref][0])
        rows[ref] = (record, row)
    if not rows:
        raise Hold("NO_ROWS", role)
    return columns, rows


def check(before, approval, candidate, key, allow_reorder=False):
    hashes = {}
    out = dict(version="1.0", edition=EDITION, status="UNVERIFIED",
               key_column=None, allow_reorder=allow_reorder, sha256=hashes)
    try:
        columns, first = parse(before, "before", key, hashes)
        col = {c: i for i, c in enumerate(columns)}
        out["key_column"] = col[key] + 1
        _, plan = parse(approval, "approval", key, hashes)
        for (ident, label), (r, (_, _, old, new)) in plan.items():
            if ident not in first or label not in col or label == key:
                raise Hold("INVALID_TARGET", "approval", record=r)
            if first[ident][1][col[label]] != old:
                raise Hold("STALE_APPROVAL", "approval", record=r)
            if old == new:
                raise Hold("NO_CHANGE", "approval", record=r)
        names, last = parse(candidate, "candidate", key, hashes)
        issues, examples = {}, []

        def flag(code, **coords):
            issues[code] = issues.get(code, 0) + 1
            if len(examples) < EXAMPLES:
                examples.append(dict(code=code, **coords))

        matched = 0
        if columns != names:
            flag("SCHEMA_CHANGED")
        else:
            for ident, (a, row) in first.items():
                if ident not in last:
                    flag("LOST_ROW", before=a)
                    continue
                b, new = last[ident]
                if a != b and not allow_reorder:
                    flag("ROW_MOVED", before=a, candidate=b)
                for i, label in enumerate(columns):
                    spec = plan.get((ident, label))
                    if spec:
                        r, change = spec
                        if new[i] == change[3]:
                            matched += 1
                        else:
                            flag("MISSED" if new[i] == row[i] else "WRONG_VALUE",
                                 before=a, candidate=b, column=i+1, approval=r)
                    elif new[i] != row[i]:
                        flag("UNAPPROVED", before=a, candidate=b, column=i+1)
            for ident, (b, _) in last.items():
                if ident not in first:
                    flag("EXTRA_ROW", candidate=b)
        out.update(status="REJECT" if issues else "MATCH", rows_before=len(first),
                   rows_candidate=len(last), approved=len(plan),
                   matched=matched if columns == names else None,
                   counts=issues, examples=examples,
                   truncated=sum(issues.values()) > len(examples))
    except Hold as e:
        out["problem"] = e.problem
    except (OSError, ValueError, csv.Error, OverflowError):
        out["problem"] = dict(code="READ_OR_FORMAT", file="inputs")
    return out


ACTIONS = {
    "NOT_FILE": "Supply an existing local regular file.",
    "BYTE_LIMIT": "Use a complete export of at most 8 MiB per file.",
    "UTF8": "Export as UTF-8 CSV.",
    "CONTROL": "Check for NUL or embedded byte-order marks.",
    "COLUMN_LIMIT": "Supply at most 100 columns per file.",
    "QUOTING": "Quote entire fields and double any internal quotes.",
    "HEADERS": "Check header spelling, whitespace and normalized duplicates.",
    "PLAN_HEADER": "Use exactly id,field,old,new in that order.",
    "KEY_MISSING": "Use the exact stable ID header from both exports.",
    "ROW_WIDTH": "Check the field count and quoting at this record.",
    "ROW_OR_CELL_LIMIT": "Use a checker that supports this many cells.",
    "UNCLEAR_ID": "Check for empty IDs, edge whitespace and control characters.",
    "AMBIGUOUS_ID": "Resolve IDs that collide after normalization and case folding.",
    "DUPLICATE": "Resolve repeated export IDs or repeated approval ID/field pairs.",
    "NO_ROWS": "Supply at least one data row after the header.",
    "INVALID_TARGET": "Check the approved ID and field. Key edits are unsupported.",
    "STALE_APPROVAL": "Reconfirm the original value against the independent approval.",
    "NO_CHANGE": "Reconfirm the approval. Old and new values must differ.",
    "READ_OR_FORMAT": "Check file access, UTF-8 CSV syntax and field length.",
    "USAGE": "Pass BEFORE.csv APPROVAL.csv CANDIDATE.csv KEY [--allow-reorder].",
}


def main(args):
    if args == ["--help"]:
        print("python catalog_check.py BEFORE.csv APPROVAL.csv CANDIDATE.csv KEY [--allow-reorder]")
        print("Approval header: id,field,old,new. Exact text. 0 MATCH / 1 REJECT / 2 UNVERIFIED.")
        print(EDITION, "rows/file:", MAX_ROWS, "cells/file:", MAX_FIELDS)
        return 0
    if len(args) == 4 or (len(args) == 5 and args[4] == "--allow-reorder"):
        result = check(*args[:4], allow_reorder=len(args) == 5)
    else:
        result = dict(status="UNVERIFIED", problem=dict(code="USAGE", file="arguments"))
    if result["status"] == "UNVERIFIED":
        problem = result["problem"]
        problem.setdefault("action", ACTIONS.get(problem["code"], "Review the inputs and rerun."))
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return {"MATCH": 0, "REJECT": 1, "UNVERIFIED": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
