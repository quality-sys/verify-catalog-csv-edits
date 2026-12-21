"""Synthetic self-test for the extracted edition. No store, network or customer files.
Run from a writable extracted folder. Removes only its own generated temporary files.
"""
import csv
import json
import sys
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parent
limits = json.loads((root.parent/"references/interface.json").read_text(encoding="utf8"))["limits_per_file"]
n = min(limits["rows"], 1000)
if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without Python optimization")
    with tempfile.TemporaryDirectory(dir=root) as d:
        files = [Path(d)/p for p in ("before.csv","approval.csv","after.csv")]
        original = [["id","price","stock"]] + [[f"{i:05}","9.00","50"] for i in range(n)]
        plan = [["id","field","old","new"],["00001","price","9.00","8.00"],["00002","price","9.00","10.00"]]
        for swapped in (False, True):
            last = [r.copy() for r in original]
            last[2][1], last[3][1] = ("10.00","8.00") if swapped else ("8.00","10.00")
            for f, rows in zip(files, (original,plan,last)):
                with f.open("w",encoding="utf-8",newline="") as out:
                    csv.writer(out,lineterminator="\n").writerows(rows)
            run = subprocess.run([sys.executable,"-I","-B","-S",str(root/"catalog_check.py"),*map(str,files),"id"],
                                 capture_output=True,timeout=60)
            data = json.loads(run.stdout)
            assert run.returncode == int(swapped)
            assert data["status"] == ("REJECT" if swapped else "MATCH")
            assert data["rows_candidate"] == n
            assert data["counts"] == ({"WRONG_VALUE":2} if swapped else {})
            assert not run.stderr
            assert data["matched"] == (0 if swapped else 2)

        def verify(args, expected, status):
            run = subprocess.run([sys.executable, "-I", "-B", "-S",
                                  str(root / "catalog_check.py"), *map(str, args)],
                                 capture_output=True, timeout=60)
            assert run.returncode == expected and not run.stderr, (status, run.returncode)
            data = json.loads(run.stdout)
            assert data["status"] == status
            return data

        with files[2].open("a", encoding="utf-8", newline="") as dst:
            dst.write("12345,12,1\n")
        limit = verify([*files, "id"], 2, "UNVERIFIED")["problem"]
        assert limit["code"] == "ROW_LIMIT" and limit["minimum_rows"] == 101
        assert limit["limit"] == 100 and limit["file"] == "candidate"
        assert limit["proposed_edition"]["available"] is False

        demo = root.parent / "examples"
        for name in ("correct", "swapped"):
            args = [demo / "before.csv", demo / "approval.csv", demo / (name + ".csv"), "variant_id"]
            if name == "correct":
                data = verify(args, 0, "MATCH")
                assert data["matched"] == data["approved"] == 3 and not data["counts"]
                assert data == verify(args, 0, "MATCH")
            else:
                data = verify(args, 1, "REJECT")
                assert data["counts"] == {"WRONG_VALUE": 2, "UNAPPROVED": 1}
                assert data["matched"] == 1
            assert "proposed_edition" not in json.dumps(data)
        stale = verify([args[2], *args[1:]], 2, "UNVERIFIED")
        assert stale["problem"]["code"] == "STALE_APPROVAL"
        assert "proposed_edition" not in stale["problem"]
        assert verify([], 2, "UNVERIFIED")["problem"]["code"] == "USAGE"
        print("PASS: examples, repeatability, 100/101 rows, stale approval and usage")
