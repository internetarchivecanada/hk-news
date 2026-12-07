# Security and accessibility checks

**Status: not passing.** 2 of 3 checks have open items. Each one below has a recommended fix. Make the fixes, then re-run the explorer-checks skill. This file is replaced on every run.

| | |
|---|---|
| Explorer | https://github.com/internetarchivecanada/hk-news |
| Commit | `85e881d0e6` on `explorer-checks` |
| Date | 2026-12-07 |
| Pages checked | `./`, `./about`, `./?site=stand&q=%E5%9C%8B%E5%AE%89`, `./writers` |
| Served from | http://127.0.0.1:18460/hk-news/ |
| Live site (headers) | https://wayback-labs.sf.archive.org/hk-news/ |
| Standard | WCAG 2.2 Level AA |
| Security references | OWASP Top 10:2025 and ASVS 5.0.0 |
| Tools | axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium |
| Reviewed by | Claude (claude-sonnet-5-5) via the explorer-checks skill |
| Skill version | 2026.11.30.1 |

## Summary

| Check | Result | Must fix | Needs review | Advisory |
|---|---|---:|---:|---:|
| Code validity | Pass | 0 | 0 | 16 |
| Code security | **Not passing** | 3 | 0 | 2 |
| Accessibility (WCAG 2.2 AA) | **Not passing** | 3 | 0 | 0 |

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

No open items.

## Code security

### `R-year` A large year in the address gives a server error

- **Must fix** · found by review · OWASP A10:2025 · ASVS V16
- **Where:** `app/app.py args_from_request/build_where`

```text
?year=99999 raises ValueError in datetime.date and returns HTTP 500.
```

**Recommended fix:** Accept a year only from 1990 to 2100, otherwise ignore it; also check that the forwarded-prefix header matches ^/[A-Za-z0-9_-]*$ before using it in a redirect.

### `S-0f513e` Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data.

- **Must fix** · found by bandit
- **Where:** `app/app.py:149`

```text
148     for t in toks:
149         out = Markup(re.sub("(" + re.escape(str(escape(t))) + ")", r"<mark>\1</mark>", str(out), flags=re.I))
150     return Markup(("… " if a else "") + str(out) + (" …" if

Review: Not an injection hole (only escaped text and literal <mark> reach Markup) but each search word is replaced inside text that already holds entities and earlier <mark> tags, so searching 'lt' or 'mark' breaks the markup. Fix: split the raw text on the search words, escape each piece, wrap the matches.
```

**Recommended fix:** See https://bandit.readthedocs.io/en/1.9.4/plugins/b704_markupsafe_markup_xss.html. If the flagged input can never come from outside (say why in the review), clear it.

### `R-pin` Requirements are not pinned to versions

- **Must fix** · found by review · OWASP A03:2025 · ASVS V15
- **Where:** `app/requirements.txt`

```text
flask, psycopg[binary], requests with no versions.
```

**Recommended fix:** Pin the versions running on the studio (pip freeze) so a reinstall cannot bring a different release.

<details><summary>Manual checklist (7 pass, 5 fail, 9 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | Scanner found none; database credentials are a host-only trust connection in run.sh, no passwords in the repository. |
| Untrusted data is escaped | fail | Jinja autoescapes every field; the one hand-built Markup highlight (app.py:149) can corrupt entities and its own tags. See S-0f513e. |
| URLs from data are safe | pass | Result links are https://web.archive.org/web/<ts>/<url>; stored urls matched by common.APPLE_RE/CITIZEN_RE/STAND_RE which require http(s). |
| Harvested data is validated | pass | classify() pattern-matches every address; dates pass ok_date(); bylines are length-limited. |
| Third-party code is pinned | n/a | No third-party scripts of ours; the studio adds its own analytics tag. |
| No mixed content | pass | Nothing loaded over http. |
| Dependencies are pinned and maintained | fail | requirements.txt lists names without versions. See R-pin. |
| Dependencies have no known vulnerabilities | pass | pip-audit reported nothing. |
| Third parties a visitor's browser contacts | pass | Only apollo.archive.org analytics, added by the studio's web server, not by this code. |
| What Pages publishes | n/a | Not served by GitHub Pages. |
| Server input is validated | fail | Queries use bound parameters (the string-built parts are fixed fragments), but year=99999 raises ValueError and returns a 500. See R-year. |
| Response headers reflect no CR or LF | fail | The 404 redirect puts the X-Forwarded-Prefix request header into Location. Werkzeug rejects newlines, and the studio proxy overwrites the header, but it is not validated. Low risk; folded into R-year fix. |
| Configuration is safe to serve | pass | No debug mode, listens on 127.0.0.1, no secret key. |
| Errors are handled and do not leak | fail | Same as R-year: one bad parameter gives a 500. |
| Commands built from data | n/a | No subprocess calls. |
| Who can write | n/a | Read-only; no routes change data. |
| Fetches of submitted URLs | n/a | The site fetches no submitted URLs. The reading job fetches only addresses matched to the three sites' hosts, from Wayback. |
| Scope of writes | n/a | No uploads. |
| Limits | n/a | No queue anyone can feed. |
| Model output is untrusted | n/a | No AI component at run time. |
| Models are pinned | n/a | No models. |

</details>

<details><summary>Cleared on review (5)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `S-7c45b5` | Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data. | `app/app.py:150` | Wraps pieces built from escape() output and literal '… ' only; same function as S-0f513e, fixed there. |
| `S-dfdf0d` | Possible SQL injection vector through string-based query construction. | `app/app.py:159` | 'where' is built in build_where() from fixed fragments; every value goes in the bound args list. |
| `S-bfa7db` | Possible SQL injection vector through string-based query construction. | `app/app.py:163` | Same 'where'; LIMIT and OFFSET and the search text are bound parameters. |
| `S-915175` | Possible SQL injection vector through string-based query construction. | `app/load_catalog.py:41` | The only interpolated text is built from the CUTOFF constant dictionary in common.py; no request input reaches it. Offline loader. |
| `S-75f625` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/cdx_pull.py:22` | Constant https://web.archive.org URL; only the host argument comes from the command line of the operator. Offline tool. |

</details>

## Accessibility (WCAG 2.2 AA)

### `A-2026b3` Page scrolls sideways at 320 px wide

- **Must fix** · found by explorer-checks · WCAG 1.4.10
- **Where:** `/hk-news/about`

```text
219px wider than the viewport
```

**Recommended fix:** Let content wrap at narrow widths: max-width:100% on media and tables in a scrolling container, no fixed widths over 320px. Data tables may scroll inside their own container.

### `A-33300d` Page scrolls sideways at 320 px wide

- **Must fix** · found by explorer-checks · WCAG 1.4.10
- **Where:** `/hk-news/writers`

```text
44px wider than the viewport
```

**Recommended fix:** Let content wrap at narrow widths: max-width:100% on media and tables in a scrolling container, no fixed widths over 320px. Data tables may scroll inside their own container.

### `R-lang` Chinese names and labels have no language attribute

- **Must fix** · found by review · WCAG 3.1.2
- **Where:** `app/templates/index.html, writers.html, about.html`

```text
蘋果日報/立場新聞/眾新聞 in the site cards, result bylines, section labels and About table are not in lang=zh-HK elements.
```

**Recommended fix:** Add lang="zh-HK" to the .zh spans, the byline link, the SECTION_ZH text and the About table names.

<details><summary>Manual checklist (34 pass, 2 fail, 15 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | pass | Only image is the Internet Archive logo with alt text 'Internet Archive'; no charts. |
| 1.3.1 Info and relationships | pass | Real h1/h2 headings, ordered list for results, th in tables, form fields have labels. Tables lack scope attributes (fix with the reflow change). |
| 1.3.2 Meaningful sequence | pass | DOM order matches visual order; flex/grid do not reorder. |
| 1.4.1 Use of color | pass | Site is named in text on every result (tag), links are underlined, active site card has a ring as well as colour. |
| 1.4.11 Non-text contrast | pass | Input borders #8a96a3 on white (>3:1); focus ring #f5b400 3px. |
| 1.4.4 Resize text / 1.4.12 Text spacing | pass | Checked at 200% zoom: text wraps, nothing cut off. |
| 1.4.10 Reflow | fail | About page scrolls sideways 219px and Writers 44px at 320px wide: wide tables. See A-2026b3, A-33300d. |
| 1.4.3 Contrast (minimum) | pass | axe found no contrast failure; tag colours white on #b3261e/#1f5f8b/#2e6b3a all above 4.5:1. |
| 2.4.4 Link purpose | pass | Result titles are the headline; 'Next page', 'Newer page' and writer names are clear in context. |
| 2.4.6 Headings and labels | pass | Headings and field labels describe their sections. |
| 3.1.1 Language of page | pass | html lang=en. |
| 2.1.1 Keyboard | pass | Only links, a form, selects and buttons; no custom widgets. |
| 2.1.2 No keyboard trap | pass | None. |
| 2.4.1 Bypass blocks | pass | header, nav, main and footer landmarks on every page (no skip link; short header). |
| 2.4.3 Focus order | pass | Tab order follows reading order; submitting reloads the page. |
| 2.4.7 Focus visible | pass | 3px outline defined for links, buttons, inputs and selects. |
| 2.4.11 Focus not obscured | pass | No sticky elements. |
| 2.5.8 Target size | pass | Pager links and buttons are well over 24px; header links are inline text. |
| 1.4.13 Content on hover or focus | n/a | No tooltips or popups. |
| 2.2.2 Pause, stop, hide | n/a | Nothing moves. |
| 3.2.2 On input | pass | No auto-submit; the Search button submits. |
| 3.3.2 Labels or instructions | pass | Every field has a visible label. |
| 4.1.2 Name, role, value | n/a | No custom widgets; native controls only. |
| 4.1.3 Status messages | pass | Result count is in a role=status paragraph. |
| 1.2.2 Captions | n/a | No audio or video. |
| 1.2.3 / 1.2.5 Audio description | n/a | No video. |
| 1.4.2 Audio control | n/a | No audio. |
| 1.3.3 Sensory characteristics | pass | No shape or colour instructions. |
| 1.3.4 Orientation | pass | Responsive, no orientation lock. |
| 1.3.5 Identify input purpose | n/a | No fields asking for personal details. |
| 1.4.5 Images of text | pass | No text in images. |
| 2.1.4 Character key shortcuts | n/a | None. |
| 2.2.1 Timing adjustable | n/a | No time limits. |
| 2.3.1 Three flashes or below threshold | pass | Nothing flashes. |
| 2.4.2 Page titled | pass | Each page has a distinct title. |
| 2.4.5 Multiple ways | pass | Navigation, search, site cards, writer list and sitemap. |
| 2.5.1 Pointer gestures | n/a | None. |
| 2.5.2 Pointer cancellation | pass | Native links and buttons. |
| 2.5.3 Label in name | pass | Visible text is the accessible name. |
| 2.5.4 Motion actuation | n/a | None. |
| 2.5.7 Dragging movements | n/a | None. |
| 3.1.2 Language of parts | fail | Chinese site names, bylines, section labels and About-page names have no lang attribute. See R-lang. |
| 3.2.1 On focus | pass | Focus changes nothing. |
| 3.2.3 Consistent navigation | pass | Same header on every page. |
| 3.2.4 Consistent identification | pass | Same names throughout. |
| 3.2.6 Consistent help | pass | Feedback link in the footer of every page. |
| 3.3.1 Error identification | pass | Empty results say so in text. |
| 3.3.3 Error suggestion | pass | Empty results suggest fewer words or ticking the unread box. |
| 3.3.4 Error prevention (legal, financial, data) | n/a | Read-only. |
| 3.3.7 Redundant entry | n/a | No process. |
| 3.3.8 Accessible authentication (minimum) | n/a | No sign-in. |

</details>

## Advisory (18)

Optional. These items never block a pass.

| Id | Check | Item | Where | Reference | Suggestion |
|---|---|---|---|---|---|
| `V-289e96` | validity | `flask.abort` imported but unused | `app/app.py:15` |  | Remove unused import: `flask.abort` |
| `V-2168b1` | validity | Multiple statements on one line (semicolon) | `app/app.py:103` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-d865af` | validity | Multiple statements on one line (semicolon) | `app/app.py:108` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-a1a691` | validity | Multiple statements on one line (semicolon) | `app/app.py:110` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-f68734` | validity | `sys` imported but unused | `app/fetch.py:12` |  | Remove unused import: `sys` |
| `V-964a26` | validity | Local variable `e` is assigned to but never used | `app/fetch.py:53` |  | Remove assignment to unused variable `e` |
| `V-f2c0ce` | validity | `io` imported but unused | `app/load_catalog.py:11` |  | Remove unused import: `io` |
| `V-518b16` | validity | Multiple imports on one line | `tools/cdx_pull.py:8` |  | Split imports |
| `V-513f32` | validity | Local variable `e` is assigned to but never used | `tools/cdx_pull.py:24` |  | Remove assignment to unused variable `e` |
| `V-fb5ab8` | validity | Multiple statements on one line (semicolon) | `tools/make_cover.py:18` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-001eae` | validity | Do not assign a `lambda` expression, use a `def` | `tools/make_cover.py:19` |  | Rewrite `f` as a `def` |
| `V-3c8bf5` | validity | Multiple statements on one line (semicolon) | `tools/make_cover.py:25` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-669c88` | validity | Multiple statements on one line (semicolon) | `tools/make_cover.py:35` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-ae90e4` | validity | Multiple statements on one line (semicolon) | `tools/make_cover.py:42` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-59ba1a` | validity | Multiple statements on one line (semicolon) | `tools/make_cover.py:45` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-60e89c` | validity | Multiple statements on one line (semicolon) | `tools/make_cover.py:58` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `S-5d7e32` | security | Try, Except, Pass detected. | `app/extract.py:69` |  | See https://bandit.readthedocs.io/en/1.9.4/plugins/b110_try_except_pass.html. If the flagged input can never come from outside (say why in the review), clear it. |
| `S-993d36` | security | No content-security-policy header | `https://wayback-labs.sf.archive.org/hk-news/` | A02:2025 · ASVS V3 | Set it; it limits the damage of any XSS that gets through; a <meta http-equiv> CSP works on static hosts. |

<!-- explorer-checks:state {"passing": false, "date": "2026-12-07", "commit": "85e881d0e643d4c34a370dfc3909b3fe4acaa882", "open": ["A-2026b3", "A-33300d", "R-lang", "R-pin", "R-year", "S-0f513e"], "titles": {"S-0f513e": "Potential XSS with ``markupsafe.Markup`` detected. Do not use ``Markup`` on untrusted data.", "A-2026b3": "Page scrolls sideways at 320 px wide", "A-33300d": "Page scrolls sideways at 320 px wide", "R-lang": "Chinese names and labels have no language attribute", "R-year": "A large year in the address gives a server error", "R-pin": "Requirements are not pinned to versions"}} -->
