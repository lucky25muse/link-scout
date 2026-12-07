# link-scout 🔎

A zero-dependency Markdown link checker written in pure Python (standard library only).
Point it at your docs and it reports the links that are broken — before your readers do.

Built during **MLH Global Hack Week: Open Source Week** (December 4–10, 2026) —
see the [event page](https://ghw.mlh.com/events/open-source-copy) for the full challenge list.

## What it checks

- **Relative file links** — `[guide](docs/guide.md)` is broken when the file is missing
  (fragments like `guide.md#setup` resolve to the file)
- **External links** (with `--online`) — sends a `HEAD` request (falling back to `GET`)
  and flags anything that doesn't answer with a 2xx/3xx status
- Inline links, images, reference-style definitions, and `<https://…>` autolinks are all
  recognised; `#anchors` and `mailto:` links are skipped

## Usage

```bash
# Check one file (offline: file links only)
python3 link_scout.py README.md

# Check a whole docs tree, including external URLs
python3 link_scout.py docs/ --online

# Slower network? Give each request more time
python3 link_scout.py . --online --timeout 20
```

Example output:

```
BROKEN  docs/index.md  ->  ../old-guide.md
link-scout: checked 42 link(s), 1 broken
```

The exit code is `0` when every checked link is fine and `1` otherwise, so it drops
straight into CI or a pre-commit hook:

```yaml
- name: Check documentation links
  run: python3 link_scout.py docs/ --online
```

## Tests

```bash
python3 -m unittest discover -s tests
```

## Requirements

Python 3.9+ — nothing to install.

## License

MIT
