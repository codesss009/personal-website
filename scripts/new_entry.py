#!/usr/bin/env python3
"""
Scaffold a new Engineering Blog post with pre-filled frontmatter.

Examples:
  python3 scripts/new_entry.py blog "Zero-Trust EKS Access with IRSA"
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
    parser = argparse.ArgumentParser(description="Create a new blog post Markdown file")
    subparsers = parser.add_subparsers(dest="kind", required=True)

    blog_p = subparsers.add_parser("blog", help="Create a new Engineering Blog post")
    blog_p.add_argument("title", help="Post title")
    blog_p.add_argument("--tags", default="AWS, Platform", help="Comma-separated tags")
    blog_p.add_argument("--description", default="Short summary shown on the Engineering Blogs index.", help="Post summary")

    args = parser.parse_args()
    slug = slugify(args.title)
    today = date.today().isoformat()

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

    if target.exists():
        print(f"Already exists: {target}", file=sys.stderr)
        sys.exit(1)

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    print(f"Created {target}")


if __name__ == "__main__":
    main()
