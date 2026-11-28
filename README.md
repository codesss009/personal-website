# `sar.ath` — Sarath Chennu

Personal website and engineering notebook of **Sarath Chennu** (AI Platform & DevOps Engineer), styled with **Instrument Sans** and **IBM Plex Mono** in a Warm Paper / Warm Charcoal editorial layout with a matte obsidian colophon footer and frosted glassmorphic pill navigation.

---

## How to Publish a New Blog Post or Must Read

You never need to write or edit HTML to publish new content—just add a `.md` file under `content/` and push to `main`. GitHub Actions builds `_site/` and deploys to `sar.ath` automatically in ~1 minute.

### Option A — Quickest Workflow (Using the Helper Script)

1. **Create the Markdown file** (date and YAML frontmatter are filled in automatically):
   ```bash
   # New Engineering Blog post -> creates content/blogs/<slug>.md
   .venv/bin/python scripts/new_entry.py blog "Zero-Trust EKS Access with IRSA" \
     --tags "AWS, Kubernetes, Security" \
     --description "Configuring OIDC and IRSA for credential-less pod access on EKS."

   # New Must Read -> creates content/reads/<slug>.md
   .venv/bin/python scripts/new_entry.py read "The Log: What every software engineer should know..." \
     --author "Jay Kreps" \
     --source "LinkedIn Engineering" \
     --type Essay \
     --url "https://..." \
     --tags "Distributed Systems, Architecture" \
     --takeaway "Why append-only logs unify data integration and stream processing."
   ```
2. **Write / edit your `.md` file**:
   - **Blogs** (`content/blogs/*.md`): Write standard Markdown below the frontmatter. The latest 3 posts automatically appear in the **Writing** section on the homepage.
   - **Must Reads** (`content/reads/*.md`): Leave the body empty for a clean external link (Patrick Collison style), or add your own personal study notes below `---` to auto-generate a `/must-reads/<slug>.html` notes page.
3. **Preview & verify locally**:
   ```bash
   .venv/bin/python scripts/build_site.py --serve
   # Open http://127.0.0.1:8000 (Ctrl+C to stop)
   ```
4. **Push to GitHub** (triggers auto-deploy to `sar.ath`):
   ```bash
   .venv/bin/python scripts/build_site.py --out _site --strict --check
   git add content/
   git commit -m "Add blog: Zero-Trust EKS Access with IRSA"
   git push origin main
   ```

### Option B — Drop a `.md` File Manually (Even Directly on GitHub UI)

Create a file in `content/blogs/<slug>.md` or `content/reads/<slug>.md` (files starting with `_` like `_template.md` are ignored):

**Blog frontmatter (`content/blogs/<slug>.md`)**
```yaml
---
title: Your Post Title
date: 2026-11-28
tags: [AWS, IAM, Security]
description: One-sentence summary shown on Engineering Blogs.
---
```

**Must Read frontmatter (`content/reads/<slug>.md`)**
```yaml
---
title: "Article or Book Title"
author: Author Name
source: Publication or Publisher
type: Essay            # Book | Paper | Essay | Article | Talk
url: https://...
date: 2026-11-28
tags: [Distributed Systems, Architecture]
takeaway: One or two sentences on why it is worth reading.
---
```

> Both `title` and `date` (`YYYY-MM-DD`) are required in CI (`--strict`).

---

## Project Structure

```text
personal-website/
├── index.html                  # Home (Hero, Currently, auto-synced Writing list)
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

## First-Time Local Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Deployment & Rollback

Pushes to `main` build `_site/` via [deploy.yml](.github/workflows/deploy.yml) and deploy directly to GitHub Pages (`sar.ath`). See [DEPLOYMENT.md](DEPLOYMENT.md) for PR validation and the 3-tier rollback runbook (including instant rollback to `v1.0-pre-redesign` via `workflow_dispatch`).
