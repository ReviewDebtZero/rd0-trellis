import json
import sys

import pytest
from rd0_trellis.bench import line_hash
from rd0_trellis.bench.cli import _pack
from rd0_trellis.bench.lint import half, parse, run
from rd0_trellis.bench.sample import load, save


def test_parse_formats(tmp_path):
    root = str(tmp_path)
    es = [
        {
            "filePath": f"{root}/1/a/x.ts",
            "messages": [
                {"line": 3, "ruleId": "no-var"},
                {"line": 4, "ruleId": None},
                {"line": 5, "ruleId": "react/x", "message": "Definition for rule 'react/x' was not found."},
            ],
        },
        {"filePath": f"{root}/1/a/y.ts", "messages": [{"fatal": True, "line": 1}]},
    ]
    r = parse("eslint", json.dumps(es), root)
    assert r["1/a/x.ts"] == [True, [[3, "no-var"]]] and r["1/a/y.ts"][0] is False
    ox = {
        "diagnostics": [
            {"filename": "1/a/x.ts", "code": "eslint(no-var)", "labels": [{"span": {"line": 2}}]},
            {"filename": "1/a/y.ts", "message": "Unexpected token"},
        ]
    }
    r = parse("oxlint", json.dumps(ox), root)
    assert r["1/a/x.ts"][1] == [[2, "eslint(no-var)"]] and r["1/a/y.ts"][0] is False
    rf = [
        {"filename": f"{root}/1/a/x.py", "code": "F401", "location": {"row": 5}},
        {"filename": f"{root}/1/a/y.py", "code": "invalid-syntax", "location": {"row": 1}},
    ]
    r = parse("ruff", json.dumps(rf), root)
    assert r["1/a/x.py"] == [True, [[5, "F401"]]] and r["1/a/y.py"][0] is False
    sg = 'log line\n{"findings": [{"file": "x.py", "start": {"line": 7}, "ruleId": "py/x"}], "stats": {}}'
    assert parse("slopgate", sg, root, "1/a")["1/a/x.py"][1] == [[7, "py/x"]]


def test_half_is_seeded_and_stable():
    pids = [str(i) for i in range(10)]
    assert half(pids, 1) == half(reversed(pids), 1) and len(half(pids, 1)) == 5


def test_pack_spec():
    assert _pack("b1=js:/t/B1.jsonl:stock ESLint") == ("b1", "js", "/t/B1.jsonl", "stock ESLint")
    assert _pack("p=py:out.jsonl") == ("p", "py", "out.jsonl", "p")
    with pytest.raises(SystemExit):
        _pack("p=rb:out.jsonl")


def _sample(tmp_path):
    """Two PRs. PR 1 adds `bad` and `ok` to x.py and later removes `bad`; PR 2 adds `fine` and is merged."""
    hb, ho, hf = line_hash("bad"), line_hash("ok"), line_hash("fine")
    s = {
        "format": 1,
        "source": {},
        "pr": {
            "1": {"merged": True, "repo": "o/r", "number": 1, "agent": "a", "size": 2},
            "2": {"merged": True, "repo": "o/r", "number": 2, "agent": "a", "size": 1},
        },
        "added": {"1|x.py": {str(hb): 1, str(ho): 1}, "2|y.py": {str(hf): 1}},
        "removed": {"1|x.py": {str(hb): 1}},
        "versions": {"1|s1|x.py": {"1": hb, "2": ho}, "2|s2|y.py": {"1": hf}},
        "trellis": [["2", "y.py", "workaround-comment", hf]],
        "commented": [["1", "x.py", hb]],
        "commented_loose": [],
    }
    p = tmp_path / "s.json.gz"
    save(s, str(p))
    files = tmp_path / "files"
    for k in s["versions"]:
        f = files / k.replace("|", "/")
        f.parent.mkdir(parents=True)
        f.write_text("x\n")
    (files / "status.json").write_text(json.dumps(dict.fromkeys(s["versions"], "ok")))
    return load(str(p)), files


def test_load_restores_int_keys(tmp_path):
    s, _ = _sample(tmp_path)
    assert s["versions"][("1", "s1", "x.py")][1] == line_hash("bad")
    assert s["added"][("1", "x.py")][line_hash("bad")] == 1


def test_lint_run_and_score(tmp_path):
    pytest.importorskip("numpy")
    from rd0_trellis.bench.score import score, table

    s, files = _sample(tmp_path)
    fake = tmp_path / "fake_ruff.py"  # flags line 1 of every file it is given, in Ruff's JSON format
    fake.write_text(
        "import json, sys\nprint(json.dumps([{'filename': f, 'code': 'X1', 'location': {'row': 1}}"
        " for f in sys.argv[1:]]))\n"
    )
    out = tmp_path / "p.jsonl"
    summary = run(str(files), str(out), f"{sys.executable} {fake}", "ruff", "py", jobs=1, log=lambda m: None)
    assert summary == {"files": 2, "not_ok": 0, "findings": 2, "chunks_failed": 0}
    res = score(s, str(files), [("p", "py", str(out), "fake")], stock={"py": "p"}, boots=50)
    m = res["languages"]["py"]["packs"]["p"]
    assert m["flagged_units"] == 2 and m["undone"] == 0.5 and m["commented_n"] == 1
    assert m["oe"] == 1.5  # 1 undone out of 2 flagged, against 1 of 3 lines undone overall
    assert m["false_alarms_per_100_prs"] == 50.0  # PR 2 is merged, flagged, and nothing flagged was undone
    t = res["languages"]["py"]["packs"]["B3py"]
    assert t["flagged_units"] == 1 and t["undone"] == 0.0
    out = table(res).split("\n\n")[0].splitlines()
    assert len({len(ln) for ln in out}) == 1  # padded columns
    assert [c.strip() for c in out[2].split("|")[1:5]] == ["py", "fake", "2", "50.0%"]
