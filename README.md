# State Department Archive

[TwitterAPI.io](https://twitterapi.io/) shut down on 2026-12-19. To back up posts with Blipbird, set `BLIPBIRD_API_KEY` in your environment and opt in explicitly:

```
pip install requests
python3 backup.py --provider blipbird --checkpoint blipbird.json --max-months 1 --until-utc=2026-01-20_17:00:00_UTC
```

Use a separate checkpoint per provider. Existing SQLite and JSONL files can be reused for the same account. Search charges apply to all posts returned, including duplicates. A month may span many pages, and search results do not guarantee complete historical coverage. Stop the command and remove the new key to disable live reads.

It dumps to a JSONL and a sqlitedb.

Now take the JSONL and fetch the media contents:

```
python3 media_backup.py \
  --jsonl statedept_backfill.jsonl \
  --media-dir media \
  --sleep 0.2
```

## Static Site

```
python3 build_site.py
cd docs
python3 -m http.server 8000
```
