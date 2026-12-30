"""trellis bench: does a lint pack point at the lines that coding agents' pull requests later undo?

Runs any ESLint, oxlint, Ruff or slopgate setup on real agent PRs from the public AIDev dataset and compares how
often flagged lines are undone with what PR size alone predicts (O/E), with bootstrap intervals, false alarms per
100 PRs, and the gap to a stock linter on the same PRs. CPU only; needs `pip install rd0-trellis[bench]`.

Steps: `sample` (from a local AIDev download) -> `fetch` (file versions from raw.githubusercontent.com) ->
`lint` (once per pack) -> `score`.
"""

JS = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")
BINS = ["1-50", "51-200", "201-1000", ">1000"]


def lang(path: str):
    return "js" if path.endswith(JS) else "py" if path.endswith(".py") else None


def line_hash(text: str) -> int:
    import hashlib

    return int.from_bytes(hashlib.blake2b(text.strip().encode(), digest_size=8).digest(), "big")
