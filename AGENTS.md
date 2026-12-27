# AGENTS.md — Context & Design Guide for `sar.ath`

Read this file before modifying anything in this repository. It captures the site's real identity, user-validated aesthetic rules, architecture, and build/deploy conventions so you do not need to scan the whole repo blindly.

---

## 1. Site Identity & Ground Truth

- **Domain / Owner**: `sar.ath` — personal website and engineering notebook of **Sarath Chennu**.
- **Role**: AI Platform & DevOps Engineer (3 years U.S. experience).
- **Experience**: **A.I Platform Engineer, Boston Scientific** (May 2023 – Aug 2026, Boston, MA) — multi-tenant AWS infrastructure for HIPAA-compliant AI workloads, led ClaudeCode rollout on AWS Bedrock with IAM tenant isolation and GenAI observability (CloudWatch LogGroups + Prometheus) across 150+ teams, CloudFormation/Terraform IaC, GitLab CI/CD, Docker/ECS/EKS + Helm + OIDC/IRSA, FinOps ($200k Valohai-to-AWS migration, 80% SageMaker orphan-tag reduction, 25% SageMaker & S3 savings, 10% CloudFront savings), Linux OOM diagnostics & CVE patching.
- **Education**: Master of Science, Computer Science — University of North Carolina at Charlotte.
- **Certifications**: AWS Certified — Solutions Architect (Associate) & Data Engineering; GCP Compute Labs; LinkedIn — GenAI Certified.
- **Real Links**: GitHub (`https://github.com/codesss009`).

> **CRITICAL — Do NOT Fabricate Content**
> Earlier versions of this repo had placeholder PhD / UNC Charlotte GPU-scheduling / Graduate Research Assistant / fake company entries and placeholder `yourprofile` / `your@email.com` / missing `cv.pdf` links. Never re-introduce PhD claims, fake roles, or dead placeholder links.

---

## 2. Design Philosophy & Hard Preferences

The site blends **A24 editorial monograph restraint**, **Anthropic warmth & grid clarity**, and **Google glassmorphic tactile polish**.

### Typography & Measure
- **Display & Prose**: `Instrument Sans` (`400`, `500`, `600`, `700`). Headings use `text-wrap: balance`. Body paragraphs (`.justified-copy`, `.prose p`, `.exp-highlights li`) use `max-width: 62ch` and desktop `text-align: justify; hyphens: auto;`.
- **Mono Metadata & Navigation**: `IBM Plex Mono` (`400`, `500`, `600`) at `12px`, `text-transform: uppercase`, `letter-spacing: 0.08em` for nav links, dates, tags, page-header kickers, and footer labels.
- **Left-Rail Section Headings** (`.split-rail .section-title` — `Currently`, `Builds`, `Writing`, `Work`, `Experience`, `Stack`, `Credentials`): Pure uppercase tracked `IBM Plex Mono` (`14px`, `letter-spacing: 0.1em`, `color: var(--text)`). Do **not** add decorative colored bars, dots, or `01 /` numbers.

### Palette & Surfaces
- **Light Mode (Warm Paper)**: `--bg: #FAF9F5`, `--surface: #F3F1EA`, `--text: #181817`, `--text-muted: #66635C`, `--accent: #B8502B` (terracotta).
- **Dark Mode (`prefers-color-scheme: dark`)**: `--bg: #161615`, `--surface: #201F1D`, `--text: #F7F6F2`, `--text-muted: #9E9B92`, `--accent: #DF7B57`.
- **Footer**: Full-bleed matte obsidian cinema black (`#121211` light / `#0D0D0C` dark, `#F7F6F2` ink, `#DF7B57` hover) anchored flush to the viewport bottom via flex-column `body`.

### Component & Anti-Slop Rules
- **Glassmorphic Pill Nav** (`.pill-nav`): Frosted glass (`backdrop-filter: blur(20px) saturate(180%)`), specular border + ambient shadow (`--shadow-pill`), capsule hover fill on desktop, solid contrasting active pill (`Home`, `Blogs`, `Builds`, `Work`). Keep the top status bar removed.
- **No Generic Bento / Card Slop**: Do not wrap blog list items, writing links, skills, or credentials in rounded drop-shadow cards. Use whitespace and subtle `1px` hairline borders (`--border`).
- **No Redundant Borders**: Keep `.writing-row` bottom-bordered only (section already provides the top border).
- **Balanced Proportions**:
  - Hero uses a **photo-free** `.split-grid` with an `Overview` left-rail label so `Sarath Chennu` stays aligned with the content column of `Currently`, `Builds`, and `Writing` without leaving an empty rail (do **not** render `sar.ath` or a role/tech tagline in the hero). Keep `assets/img/profile.jpg` retained in the repo even though it is not rendered on the page.
  - Keep the `Stack` section in `work/index.html` as a quiet 3-row hairline `<dl>` (no tag-pill cloud or junior filler like `Git`/`Jira`).
  - Keep AWS certifications grouped cleanly without repeating `AWS Certified`.
- **Mobile Rules (`<= 900px` / `<= 820px` / `<= 460px`)**:
  - **No mobile justification rivers**: Force `text-align: left; word-spacing: normal; hyphens: none;` below `900px`, with generous `1.65rem` (`1.5rem` at `<= 460px`) horizontal `.container` gutters and `1.56–1.62` line-height.
  - **Mobile Pill Nav**: Keep `.pill-nav` width snug (`width: max-content`), taller (`46px` / `44px` buttons), static `19px` SVG icons for `Home` and `Work`, and full text for `Blogs` and `Builds`—with **no hover swaps or expansion animations** on mobile.
  - **Mobile Work Header**: `.exp-org` (`Boston Scientific`) stacks cleanly over `.exp-role` (`A.I Platform Engineer` in `--accent`, no vertical divider), with `.rail-sub` inline (`May 2023 – Aug 2026 · Boston, MA`).
  - **Compact Mobile Footer**: Hide `.footer-tagline` and `.footer-heading`, and lay `.footer-links` out inline horizontally so the obsidian footer stays compact.
- **Open Source Two-Tier Hierarchy**: Keep featured repos (`gpt-abliterate`, `kyl`, `agent-kit (music-agent)`) at full editorial weight and native macOS utilities (`token-bar` → agent-kit site `#token-bar`, `clean-thy-mac` → GitHub) visibly quieter and compact. No cards, icons, or drop shadows.
- **Architecture Diagrams (Inline SVG Standard)**: Never embed ASCII diagrams or external CDN/raster images (e.g. Medium JPEGs) in blog posts. Always draw theme-adaptive inline `<svg>` diagrams inside `<figure class="arch-diagram"><div class="arch-diagram-scroll"><svg class="arch-svg" viewBox="0 0 W H" role="img" aria-label="...">...</svg></div><figcaption>...</figcaption></figure>`:
  - **Canvas & framing**: `viewBox` width `640–680` with `12–14px` side margins; `.arch-diagram` provides the `var(--surface)` card, `1px` `var(--border)` hairline, `8px` radius, horizontal scroll safety on mobile (`min-width: 520px`), and bottom-bordered mono `<figcaption>`.
  - **Nodes (never use hard-coded hex colors, gradients, or drop shadows)**:
    - `.diag-box` — neutral node (`fill: var(--bg)`, `stroke: var(--border-strong)`, `stroke-width: 1.2`, `rx="6"` for worker/leaf nodes or `rx="8"` for primary nodes).
    - `.diag-box-accent` — focal/target/trust-boundary node (`stroke: var(--accent)`, `stroke-width: 1.4`). Reserve for 1–2 key nodes per diagram so terracotta stays restrained.
    - `.diag-box-soft` — destination/storage/stacked back-plate node (`fill: var(--code-bg)`, `stroke: var(--border)`, `stroke-width: 1.1`). Use offset stacked `<rect>` layers (`+6..8px` x, `-5..6px` y) to imply multiplicity (e.g. multiple AWS Regions or Tags).
  - **Connectors & arrowheads**:
    - `.diag-line` / `.diag-arrow` (`var(--text-muted)`) for secondary or structural flows; `.diag-line-accent` / `.diag-arrow-accent` (`var(--accent)`) for the primary/critical hop (e.g. `sts:AssumeRole`, auto-join, cost/IAM boundary).
    - Use `stroke-dasharray="4 3"` for optional/copy/reference relationships (e.g. `copy from`).
    - Draw arrowheads as clean inline `<polygon>` triangles (`~8px` long, `±4px` wide) ending flush at node edges (`1px` gap).
    - When placing text directly on an intersecting line, back it with a small `<rect rx="4" style="fill: var(--surface);">` pill mask so lines never strike through letters.
  - **Typography inside SVG**:
    - `.diag-title` (`Instrument Sans`, `13px`, `600`, `var(--text)`) for node names.
    - `.diag-label` (`IBM Plex Mono`, `11px`, `500`, `var(--text)`) for resource IDs, ARNs, buckets, and ASG names.
    - `.diag-sub` (`IBM Plex Mono`, `10px`, `var(--text-muted)`) for subtitles, roles, ports, and arrow annotations.
    - `.diag-accent-text` (`IBM Plex Mono`, `10px`, `500`, `var(--accent)`) for key tags/states (`Macie Enabled`, `APPLICATION`, `sts:AssumeRole`).
  - **Canonical examples**: [macie-reports.md](content/blogs/macie-reports.md), [role-chaining.md](content/blogs/role-chaining.md), [inference-profiles.md](content/blogs/inference-profiles.md), and [ray-distributed-ml.md](content/blogs/ray-distributed-ml.md).
- **Shared Chrome**: Navigation (including `.nav-icon-pill` SVGs for `Home`/`Work`) and the 3-column obsidian footer live in three places—keep them synchronized when changing site-wide links:
  1. `index.html` (depth 0)
  2. `work/index.html` (depth 1)
  3. `render_page()` in `scripts/build_site.py` (depths 1 & 2)

---

## 3. Repository Map

```text
index.html                      # Home (Hero, Currently, Builds, auto-synced Writing list)
work/index.html                 # Canonical Work & Resume page
work/experience.html            # Meta-refresh redirect to work/index.html
assets/css/style.css            # Complete design system (light, dark, grain, syntax theme, SVG diagrams, mobile)
assets/js/site.js               # Progressive enhancement (scrolled nav, reveal, progress bar, copy button)
assets/img/favicon.svg          # Adaptive light/dark editorial serif "S." favicon
assets/img/grain.png            # Seamless 160x160 grayscale paper/film grain tile
assets/img/profile.jpg          # Retained in repo (not rendered on page)
content/blogs/*.md              # Blogs Markdown sources (_template.md ignored)
scripts/build_site.py           # Declarative static builder -> _site/ + link checker + dev server
scripts/new_entry.py            # CLI scaffolder for new blog Markdown files
.github/workflows/deploy.yml    # PR check + GitHub Pages deploy + ref rollback workflow
netlify.toml                    # Netlify build config (installs deps, builds _site/, publishes _site/)
DEPLOYMENT.md                   # Release & 3-tier rollback runbook
```

Note: `main` is **source-only** (`_site/` and `.venv/` are gitignored). Do not commit generated HTML into `blog/`, `open-source/`, or `_site/`—GitHub Actions and Netlify both build `_site/` from source.

> **Deployment Gotcha (Netlify vs. GitHub Pages):** Because `blog/` and `open-source/` are only generated into `_site/` by `scripts/build_site.py`, any static host (like Netlify) that serves the raw repo root instead of building and publishing `_site/` will serve `index.html` and `work/` normally while **404ing on `blog/` and `open-source/`**. Keep `netlify.toml` intact (`command` building `_site/` + `publish = "_site"`), and keep any future hosting configs aligned with `.github/workflows/deploy.yml` and `requirements.txt`.

---

## 4. Common Commands

```bash
# Activate local venv (configured with markdown + pyyaml + pygments)
source .venv/bin/activate

# Build into _site/ with strict frontmatter & broken-link checks
python3 scripts/build_site.py --out _site --strict --check

# Build and preview locally at http://127.0.0.1:8000
python3 scripts/build_site.py --serve

# Scaffold a new blog post
python3 scripts/new_entry.py blog "Post Title"
```

Always run `python3 scripts/build_site.py --out _site --strict --check` before committing any edit.
