#!/usr/bin/env python3
"""
Scaffold a new Engineering Blog post or Must Read entry with pre-filled frontmatter.

Examples:
  python3 scripts/new_entry.py blog "Zero-Trust EKS Access with IRSA"
  python3 scripts/new_entry.py read "Designing Data-Intensive Applications" --author "Martin Kleppmann" --type Book --url "https://dataintensive.net/"
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path


def slugify(text: str) -> str:
    """Convert a title into a lowercase URL-safe slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "untitled"


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a new blog post or must-read Markdown file")
    subparsers = parser.add_subparsers(dest="kind", required=True)

    blog_p = subparsers.add_parser("blog", help="Create a new Engineering Blog post")
    blog_p.add_argument("title", help="Post title")
    blog_p.add_argument("--tags", default="AWS, Platform", help="Comma-separated tags")
    blog_p.add_argument("--description", default="Short summary shown on the Engineering Blogs index.", help="Post summary")

    read_p = subparsers.add_parser("read", help="Create a new Must Read entry")
    read_p.add_argument("title", help="Book, paper, or article title")
    read_p.add_argument("--author", default="Author Name", help="Author name")
    read_p.add_argument("--source", default="", help="Publication or publisher (optional)")
    read_p.add_argument("--type", dest="read_type", default="Article", help="Book | Paper | Essay | Article | Talk")
    read_p.add_argument("--url", default="https://example.com", help="External link to the source")
    read_p.add_argument("--tags", default="Systems, Architecture", help="Comma-separated tags")
    read_p.add_argument("--takeaway", default="Why this is worth reading.", help="One-sentence takeaway")

    args = parser.parse_args()
    slug = slugify(args.title)
    today = date.today().isoformat()

    if args.kind == "blog":
        target = Path("content/blogs") / f"{slug}.md"
        tags = ", ".join(t.strip() for t in args.tags.split(",") if t.strip())
        content = f"""---
title: "{args.title}"
date: {today}
tags: [{tags}]
description: "{args.description}"
---

## Introduction

Write your post here.
"""
    else:
        target = Path("content/reads") / f"{slug}.md"
        tags = ", ".join(t.strip() for t in args.tags.split(",") if t.strip())
        source_line = f'source: "{args.source}"\n' if args.source else ""
        content = f"""---
title: "{args.title}"
author: "{args.author}"
{source_line}type: {args.read_type}
url: {args.url}
date: {today}
tags: [{tags}]
takeaway: "{args.takeaway}"
---

"""

    if target.exists():
        print(f"Already exists: {target}", file=sys.stderr)
        sys.exit(1)

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    print(f"Created {target}")


if __name__ == "__main__":
    main()
