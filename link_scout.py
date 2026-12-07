#!/usr/bin/env python3
"""link-scout: a zero-dependency Markdown link checker.

Scans Markdown files for links and reports the ones that look broken:

* relative file links whose target does not exist on disk
* (with --online) http(s) links that do not return a 2xx/3xx status

Usage:
    python3 link_scout.py README.md
    python3 link_scout.py docs/ --online
    python3 link_scout.py . --online --timeout 5

Exit code is 0 when every checked link is fine, 1 otherwise, so it can
gate a CI job or a pre-commit hook. Standard library only.
"""

import argparse
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

# [text](target) and ![alt](target), target may carry an optional "title".
LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*([^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")
# Reference-style definitions: [label]: target
REF_RE = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+)", re.MULTILINE)
# Bare autolinks: <https://example.com>
AUTO_RE = re.compile(r"<(https?://[^>\s]+)>")


def strip_code(text):
    """Remove fenced code blocks and inline code spans.

    Links written inside code examples are documentation *about* links,
    not links a reader can click, so they must not be checked.
    """
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    text = re.sub(r"~~~.*?~~~", "", text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]*`", "", text)
    return text


def extract_links(text):
    """Return every link target found in a Markdown string."""
    text = strip_code(text)
    links = []
    links.extend(LINK_RE.findall(text))
    links.extend(REF_RE.findall(text))
    links.extend(AUTO_RE.findall(text))
    return links


def classify(target):
    """Bucket a link target: 'anchor', 'external', 'mailto', or 'file'."""
    if target.startswith("#"):
        return "anchor"
    if target.startswith(("http://", "https://")):
        return "external"
    if target.startswith("mailto:"):
        return "mailto"
    return "file"


def check_file_link(target, base_dir):
    """A file link is fine when the path (sans #fragment) exists."""
    path_part = target.split("#", 1)[0].split("?", 1)[0]
    if not path_part:
        return True
    return (base_dir / path_part).exists()


def check_external_link(target, timeout=10):
    """HEAD the URL (falling back to GET); fine on any 2xx/3xx."""
    for method in ("HEAD", "GET"):
        request = urllib.request.Request(
            target, method=method, headers={"User-Agent": "link-scout/1.0"}
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return 200 <= response.status < 400
        except urllib.error.HTTPError as error:
            if method == "HEAD" and error.code in (403, 405, 501):
                continue  # some servers refuse HEAD; retry with GET
            return 200 <= error.code < 400
        except (urllib.error.URLError, TimeoutError, ValueError):
            return False
    return False


def iter_markdown_files(paths):
    """Yield .md files from files/directories given on the command line."""
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            yield from sorted(path.rglob("*.md"))
        elif path.is_file():
            yield path
        else:
            print(f"warning: {raw} does not exist, skipping", file=sys.stderr)


def scout(paths, online=False, timeout=10):
    """Check every link under paths. Returns (checked, problems)."""
    checked = 0
    problems = []
    for md_file in iter_markdown_files(paths):
        text = md_file.read_text(encoding="utf-8", errors="replace")
        for target in extract_links(text):
            kind = classify(target)
            if kind in ("anchor", "mailto"):
                continue
            if kind == "external" and not online:
                continue
            checked += 1
            ok = (
                check_external_link(target, timeout)
                if kind == "external"
                else check_file_link(target, md_file.parent)
            )
            if not ok:
                problems.append((str(md_file), target))
    return checked, problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", help="Markdown files or directories")
    parser.add_argument(
        "--online", action="store_true", help="also check http(s) links over the network"
    )
    parser.add_argument("--timeout", type=float, default=10, help="per-request timeout (s)")
    args = parser.parse_args(argv)

    checked, problems = scout(args.paths, online=args.online, timeout=args.timeout)
    for source, target in problems:
        print(f"BROKEN  {source}  ->  {target}")
    print(f"link-scout: checked {checked} link(s), {len(problems)} broken")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
