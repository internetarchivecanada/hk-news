# Explorer validation report: Hong Kong's Closed News Sites, Rebuilt

Live: https://wayback-labs.sf.archive.org/hk-news/ · Repository: internetarchivecanada/hk-news · Commit bf43160 (fixes on branch explorer-checks) · Checked 2026-12-07 (re-run after fixes) · skill 2026.11.30.1
Pages: home, About, a Stand News search, Writers. Full detail: security-accessibility-checks.md.

## Summary: all three checks pass

| Category | Open must-fix | Fixed in this run |
|---|---|---|
| Accessibility | 0 | 3 (two sideways-scroll tables at 320 px, language of Chinese names) |
| Security | 0 | 3 (search highlight markup, large year gave a server error, unpinned requirements) |
| Code validity | 0 (7 style notes remain) | unused imports and variables |
| Best practices: missing element | not checked (the design checker was not run) | |

Each fix is its own commit on explorer-checks (e00e2b3 security, 522b21f accessibility, bf43160 validity). No issues were filed.

## Looked at, not failing
Every other WCAG 2.2 A and AA item was reviewed (most are n/a: no media, no widgets, no sign-in). SQL built from strings is fixed fragments with bound values; links to Wayback are always https; no secrets; debug off, listening on 127.0.0.1; pip-audit clean.

## Not decided / could not check
A content security policy is advisory only: the studio's web server injects an analytics script, so a policy needs that script's hash. The host the studio runs on was not checked. The re-run started the fixed code on this Mac against the studio's database through a tunnel; the live studio still runs the old code until the branch is merged and deployed.
