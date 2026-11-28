# `sar.ath` — Sarath Chennu

Personal website and engineering notebook of **Sarath Chennu** (AI Platform & DevOps Engineer), styled with **Instrument Sans** and **IBM Plex Mono** in a Warm Paper / Warm Charcoal editorial layout with a matte obsidian colophon footer and frosted glassmorphic pill navigation.

## Project Structure

```text
personal-website/
├── index.html                  # Home (Hero, Currently, latest Writing)
├── work/
│   ├── index.html              # Experience, balanced skills, credentials
│   └── experience.html         # Redirect to work/index.html
├── content/
│   ├── blogs/                  # Engineering Blogs Markdown sources (*.md)
│   └── reads/                  # Must Reads Markdown sources (*.md)
├── assets/
│   ├── css/style.css           # Design system (Warm Paper / Charcoal + Obsidian Footer)
│   └── img/profile.jpg
├── scripts/
│   ├── build_site.py           # Static site builder -> _site/ + link checker + dev server
│   └── new_entry.py            # CLI helper to scaffold blogs & must-reads
├── .github/workflows/
│   └── deploy.yml              # PR validation, GitHub Pages deploy & ref rollback
├── AGENTS.md                   # Design & architecture context for AI coding agents
├── DEPLOYMENT.md               # Deployment & 3-tier rollback runbook
└── requirements.txt
```

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Build into _site/, validate all links, and preview at http://127.0.0.1:8000
python3 scripts/build_site.py --serve
```

Strict CI build & link verification:

```bash
python3 scripts/build_site.py --out _site --strict --check
```

## Adding Content

### Engineering Blog Post
```bash
python3 scripts/new_entry.py blog "Zero-Trust EKS Access with IRSA"
```
Edit the generated file under `content/blogs/` (`_template.md` is ignored by the builder). The latest 3 posts are automatically synced onto the homepage **Writing** list during build.

### Must Read Entry
```bash
python3 scripts/new_entry.py read "Designing Data-Intensive Applications" \
  --author "Martin Kleppmann" \
  --type Book \
  --url "https://dataintensive.net/" \
  --takeaway "Essential mental models for replication, consensus, and event logs."
```
Add optional Markdown notes below the frontmatter in `content/reads/<slug>.md` to automatically generate a dedicated notes page at `/must-reads/<slug>.html`.

## Deployment & Rollback

Pushes to `main` build `_site/` via [deploy.yml](.github/workflows/deploy.yml) and deploy directly to GitHub Pages (`sar.ath`). See [DEPLOYMENT.md](DEPLOYMENT.md) for the PR validation workflow and 3-tier rollback strategy (including the `v1.0-pre-redesign` baseline tag).
