# Explorer validation report: Hong Kong's Closed News Sites, Rebuilt

Live: https://wayback-labs.sf.archive.org/hk-news/ · Repository: internetarchivecanada/hk-news · Commit 85e881d · Checked 2026-12-07 · skill 2026.11.30.1
Pages: home, About, a Stand News search, Writers. Full detail: security-accessibility-checks.md.

## Summary (must-fix items, none filed as issues)

| Category | Must fix |
|---|---|
| Accessibility | 3 |
| Security | 3 |
| Code validity | 0 (16 style notes) |
| Best practices: missing element | not checked (the design checker was not run) |

## Findings

| What | Category | Where |
|---|---|---|
| About page scrolls sideways at 320 px wide | Accessibility, WCAG 1.4.10 | about.html table |
| Writers page scrolls sideways at 320 px wide | Accessibility, WCAG 1.4.10 | writers.html table |
| Chinese names and labels have no language attribute | Accessibility, WCAG 3.1.2 | index, writers, About templates |
| Search highlighting can break its own markup when a word matches inside an entity or tag | Security (output handling), A05:2025 · ASVS V1 | app/app.py:149 |
| A large year in the address gives a server error | Security, A10:2025 · ASVS V16 | app/app.py |
| Requirements not pinned to versions | Security, A03:2025 · ASVS V15 | app/requirements.txt |

## Looked at, not failing
Every other WCAG 2.2 A and AA item was reviewed (most are n/a: no media, no widgets, no sign-in). SQL built from strings is fixed fragments with bound values; links to Wayback are always https; no secrets; debug off, listening on 127.0.0.1; pip-audit clean.

## Not decided / could not check
A content security policy is advisory only: the studio's web server injects an analytics script, so a policy needs that script's hash. The host the studio runs on was not checked. The checks ran against the live app through a tunnel; the code needs the studio's database, so it was not started from the repository.
