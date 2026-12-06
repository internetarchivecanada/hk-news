# hk-news — Hong Kong's Closed News Sites, Rebuilt

Search and browse Apple Daily, Stand News and Citizen News, rebuilt from Wayback Machine copies.
Served at https://wayback-labs.sf.archive.org/hk-news/ (Wayback Machine Labs).

## Pieces
- `tools/cdx_pull.py` pulls the Wayback capture index for each site's host (standard library only).
- `app/common.py` database schema, address rules (`classify`), Chinese search keys.
- `app/load_catalog.py` loads the index files into the `articles` table (one row per article).
- `app/fetch.py` reads title, writer, date and text from each saved copy (`app/extract.py`, one rule set per site).
- `app/app.py` Flask pages: article list and search, writers, About, sitemap.
- `run.sh`, `crawl.sh`, `launchd.plist`, `crawl.plist` studio daemons.

Data (Postgres database `hknews`, index files) stays on the studio and is not in this repository.
