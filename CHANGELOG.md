# Changelog

## v0.1.1 (unreleased)

- `trellis audit` labels fewer statements as enforceable by mistake:
  - negations match whole words only, so `no` no longer matches inside `now`, `node` or `non-test`;
  - a ban must sit in the same clause as its negation;
  - CLI flags and compiler attributes (names starting with `-` or `#`) are not treated as banned names;
  - a package ban needs package wording ("library", "package", "module", "dependency");
  - Python guidance (`.py`, `def`, `list[str]`, `noqa`, ...) is no longer mapped to ESLint rules;
  - "dead code" and "out of scope" alone no longer count as checkable rules.
- `===` is recognised as a strict-equality rule only when it is the preferred form.
- Regression tests for these cases (47 tests in total).
- Repo moved to `ReviewDebtZero/rd0-trellis`; package URLs, citation and Action snippet updated.
- Zenodo metadata (`.zenodo.json`): each GitHub release is archived with a DOI.

## v0.1.0

- First release: `trellis audit`, `trellis scan`, `trellis check`, the GitHub Action and the Python API.
