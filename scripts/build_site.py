#!/usr/bin/env python3
"""
Static site builder for sar.ath.

Reads Markdown sources from:
  - content/blogs/*.md -> <out>/blog/index.html + <out>/blog/posts/<slug>.html

Generates:
  - <out>/open-source/index.html (curated open-source work & native macOS utilities)

Copies static pages and assets (index.html, work/, assets/, CNAME if present) into <out>.
Files beginning with '_' (e.g. _template.md) are ignored.

Usage:
  python3 scripts/build_site.py --out _site --strict --check
  python3 scripts/build_site.py --serve
"""

from __future__ import annotations

import argparse
import functools
import html
import http.server
import re
import shutil
import subprocess
import sys
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path

try:
    import markdown
    import yaml
except ImportError:
    print("Missing dependencies. Run: pip install -r requirements.txt", file=sys.stderr)
    sys.exit(1)

BLOGS_DIR = Path("content/blogs")
STATIC_DIRS = [Path("assets"), Path("work")]
STATIC_FILES = [Path("index.html"), Path("CNAME")]

HOME_ICON_SVG = (
    '<svg class="nav-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true"><path d="M3 10.5L12 3l9 7.5"/>'
    '<path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5"/></svg>'
)

WORK_ICON_SVG = (
    '<svg class="nav-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true"><rect x="3" y="7" width="18" height="13" rx="2"/>'
    '<path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M3 12h18"/></svg>'
)

NAV_ITEMS = [
    ("home", "Home", "index.html", HOME_ICON_SVG),
    ("blog", "Engineering Blogs", "blog/index.html", ""),
    ("open-source", "Open Source", "open-source/index.html", ""),
    ("work", "Work", "work/index.html", WORK_ICON_SVG),
]


class LinkExtractor(HTMLParser):
    """Collect local href and src targets from generated HTML."""

    def __init__(self) -> None:
        super().__init__()
        self.targets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        for key in ("href", "src"):
            val = attr_map.get(key)
            if val:
                self.targets.append(val)


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """Split YAML frontmatter from Markdown body."""
    if not content.startswith("---"):
        return {}, content
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", content, re.DOTALL)
    if not match:
        return {}, content
    fm = yaml.safe_load(match.group(1)) or {}
    if not isinstance(fm, dict):
        raise ValueError("Frontmatter must be a YAML mapping")
    return fm, match.group(2).lstrip("\n")


def infer_title(body: str, slug: str) -> tuple[str, str]:
    """Return (title, remaining_body), stripping leading H1 if present."""
    lines = body.splitlines()
    for idx, line in enumerate(lines):
        if line.startswith("# "):
            title = line[2:].strip()
            remaining = "\n".join(lines[idx + 1 :]).lstrip("\n")
            return title, remaining
    return slug.replace("-", " ").title(), body


def strip_markdown(text: str) -> str:
    """Strip inline Markdown formatting for plain-text summaries."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*", r"\1", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    text = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", text)
    return text.strip()


def infer_description(body: str) -> str:
    """Extract the first prose paragraph from Markdown body."""
    for line in body.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith(("#", "```", "*", "-", ">", "|")):
            return strip_markdown(stripped)[:220]
    return ""


def parse_date(raw_date, source_path: Path, strict: bool) -> datetime:
    """Parse YAML date/str or resolve from git commit history when not strict."""
    if isinstance(raw_date, datetime):
        return raw_date.replace(hour=0, minute=0, second=0, microsecond=0)
    if isinstance(raw_date, date):
        return datetime(raw_date.year, raw_date.month, raw_date.day)
    if isinstance(raw_date, str) and raw_date.strip():
        return datetime.strptime(raw_date.strip(), "%Y-%m-%d")

    if strict:
        raise ValueError(f"{source_path}: missing required 'date' (YYYY-MM-DD) in frontmatter")

    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%cs", "--", str(source_path)],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if out:
            return datetime.strptime(out, "%Y-%m-%d")
    except (subprocess.SubprocessError, OSError):
        pass

    return datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)


def format_date(dt: datetime) -> str:
    """Format date in editorial style, e.g. 'May 8, 2026'."""
    return f"{dt.strftime('%b')} {dt.day}, {dt.year}"


def render_tags(tags: list[str] | str | None) -> str:
    """Render tag chips HTML."""
    if not tags:
        return ""
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    items = "".join(f'<span class="tag">{html.escape(str(t))}</span>' for t in tags)
    return f'<div class="tag-list">{items}</div>'


def render_page(
    *,
    title: str,
    description: str,
    active_nav: str,
    depth: int,
    body_html: str,
) -> str:
    """Render a complete HTML page sharing the unified A24 shell."""
    prefix = "../" * depth
    nav_parts = []
    for key, label, href, icon_svg in NAV_ITEMS:
        classes = ["active"] if key == active_nav else []
        if icon_svg:
            classes.append("nav-icon-pill")
            inner = f'{icon_svg}<span class="nav-label">{html.escape(label)}</span>'
        else:
            inner = html.escape(label)
        class_attr = f' class="{" ".join(classes)}"' if classes else ""
        nav_parts.append(
            f'            <li><a href="{prefix}{href}"{class_attr} aria-label="{html.escape(label)}">{inner}</a></li>'
        )
    nav_links = "\n".join(nav_parts)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(title)}</title>
    <meta name="description" content="{html.escape(description)}">
    <link rel="stylesheet" href="{prefix}assets/css/style.css?v=20261224c">
</head>
<body>

    <nav class="pill-nav" aria-label="Primary">
        <ul>
{nav_links}
        </ul>
    </nav>

    <main class="container page-main fade-in">
{body_html}
    </main>

    <footer class="footer">
        <div class="container">
            <div class="footer-grid">
                <div>
                    <div class="footer-brand">Sarath Chennu</div>
                    <p class="footer-tagline">
                        AI Platform &amp; DevOps Engineer building multi-tenant AWS, Bedrock, and Kubernetes infrastructure for regulated AI workloads.
                    </p>
                </div>
                <div>
                    <span class="footer-heading">Navigate</span>
                    <ul class="footer-links">
                        <li><a href="{prefix}index.html">Home</a></li>
                        <li><a href="{prefix}blog/index.html">Engineering Blogs</a></li>
                        <li><a href="{prefix}open-source/index.html">Open Source</a></li>
                        <li><a href="{prefix}work/index.html">Work</a></li>
                    </ul>
                </div>
                <div>
                    <span class="footer-heading">Elsewhere</span>
                    <ul class="footer-links">
                        <li><a href="https://github.com/codesss009" target="_blank" rel="noopener noreferrer">GitHub &#8599;</a></li>
                        <li>AWS Certified · SAA &amp; Data Engineering</li>
                        <li>M.S. CS · UNC Charlotte</li>
                    </ul>
                </div>
            </div>
            <div class="footer-bottom">
                <p>&copy; 2026 Sarath Chennu</p>
                <p>Boston, MA</p>
            </div>
        </div>
    </footer>

</body>
</html>
"""


def collect_markdown_files(directory: Path) -> list[Path]:
    """Return sorted Markdown files excluding templates starting with '_'."""
    if not directory.exists():
        return []
    return sorted(p for p in directory.glob("*.md") if not p.name.startswith("_"))


def build_blogs(out_dir: Path, md: markdown.Markdown, strict: bool) -> list[dict]:
    """Compile content/blogs/*.md into blog/index.html and blog/posts/*.html."""
    blog_out = out_dir / "blog"
    posts_out = blog_out / "posts"
    posts_out.mkdir(parents=True, exist_ok=True)

    posts = []
    for md_file in collect_markdown_files(BLOGS_DIR):
        fm, body = parse_frontmatter(md_file.read_text(encoding="utf-8"))
        slug = md_file.stem

        if fm.get("title"):
            title = str(fm["title"]).strip()
        elif strict:
            raise ValueError(f"{md_file}: missing required 'title' in frontmatter")
        else:
            title, body = infer_title(body, slug)

        dt = parse_date(fm.get("date"), md_file, strict=strict)
        date_str = format_date(dt)
        description = str(fm.get("description") or infer_description(body)).strip()
        tags = fm.get("tags") or []

        md.reset()
        rendered_body = md.convert(body)

        article_html = f"""        <article class="post-content">
            <div class="back-link">
                <a href="../index.html">&larr; Back to Engineering Blogs</a>
            </div>

            <header class="post-header">
                <div class="post-meta">
                    <time datetime="{dt.strftime('%Y-%m-%d')}">{date_str}</time>
                </div>
                <h1 class="post-title">{html.escape(title)}</h1>
                {render_tags(tags)}
            </header>

            <div class="prose">
{rendered_body}
            </div>

            <div class="back-link post-footer-nav">
                <a href="../index.html">&larr; Back to Engineering Blogs</a>
            </div>
        </article>"""

        (posts_out / f"{slug}.html").write_text(
            render_page(
                title=f"{title} — Sarath Chennu",
                description=description or title,
                active_nav="blog",
                depth=2,
                body_html=article_html,
            ),
            encoding="utf-8",
        )

        posts.append(
            {
                "slug": slug,
                "title": title,
                "date": dt,
                "date_str": date_str,
                "description": description,
                "tags": tags,
            }
        )

    posts.sort(key=lambda p: p["date"], reverse=True)

    if posts:
        entries_html = "\n".join(
            f"""            <article class="entry-item">
                <div class="post-meta">
                    <time datetime="{p['date'].strftime('%Y-%m-%d')}">{p['date_str']}</time>
                </div>
                <h2><a href="posts/{p['slug']}.html">{html.escape(p['title'])}</a></h2>
                <p class="entry-summary">{html.escape(p['description'])}</p>
                {render_tags(p['tags'])}
            </article>"""
            for p in posts
        )
        list_block = f'        <div class="entries-list">\n{entries_html}\n        </div>'
    else:
        list_block = """        <div class="empty-state">
            <p>No engineering posts published yet. Add a Markdown file under <code>content/blogs/</code> to publish.</p>
        </div>"""

    index_body = f"""        <div class="reading-stage">
            <header class="page-header">
                <span class="section-title">Engineering Blogs</span>
                <h1>Architecture &amp; Field Notes</h1>
                <p class="page-lead">
                    Writing on multi-tenant AWS infrastructure, IAM security boundaries, Amazon Bedrock,
                    Kubernetes, and platform operations.
                </p>
            </header>

{list_block}
        </div>"""

    (blog_out / "index.html").write_text(
        render_page(
            title="Engineering Blogs — Sarath Chennu",
            description="Engineering writing on AWS, GenAI infrastructure, IAM security, and platform engineering.",
            active_nav="blog",
            depth=1,
            body_html=index_body,
        ),
        encoding="utf-8",
    )
    return posts


def sync_homepage_writing(out_dir: Path, posts: list[dict]) -> None:
    """Populate the RECENT_WRITING block on _site/index.html with up to 3 latest posts."""
    home_file = out_dir / "index.html"
    if not home_file.exists():
        return
    content = home_file.read_text(encoding="utf-8")
    pattern = re.compile(
        r"<!-- RECENT_WRITING_START -->.*?<!-- RECENT_WRITING_END -->",
        re.DOTALL,
    )
    if not pattern.search(content):
        return

    rows = "\n".join(
        f"""                        <li class="writing-row">
                            <a href="blog/posts/{p['slug']}.html">
                                <span class="writing-title">{html.escape(p['title'])}</span>
                                <span class="writing-date">{p['date_str']}</span>
                            </a>
                        </li>"""
        for p in posts[:3]
    )
    replacement = (
        "<!-- RECENT_WRITING_START -->\n"
        '                    <ul class="writing-list">\n'
        f"{rows}\n"
        "                    </ul>\n"
        "                    <!-- RECENT_WRITING_END -->"
    )
    home_file.write_text(pattern.sub(replacement, content, count=1), encoding="utf-8")


def build_open_source(out_dir: Path) -> None:
    """Generate open-source/index.html with featured repositories and compact utilities."""
    os_out = out_dir / "open-source"
    os_out.mkdir(parents=True, exist_ok=True)

    index_body = """        <div class="reading-stage">
            <header class="page-header">
                <span class="section-title">Open Source</span>
                <h1>Tools &amp; Models</h1>
                <p class="page-lead">
                    Tools, models, and native macOS apps I built to solve real annoyances—small,
                    inspectable, and honest about how they work.
                </p>
            </header>

            <div class="entries-list">
                <article id="gpt-abliterate" class="entry-item">
                    <div class="post-meta">
                        <span>Interpretability · Python · 2026</span>
                    </div>
                    <h2><a href="https://codesss009.github.io/gpt-abliterate/interactive/explorer.html" target="_blank" rel="noopener noreferrer">gpt-abliterate<span class="source-sub">gpt-oss-20b</span></a></h2>
                    <p class="entry-summary">
                        Native MLX abliteration of OpenAI's <code>gpt-oss-20b</code> (32-expert MoE, mixed Q8 / MXFP4)
                        on a 24 GB Apple M4 Pro. Drops harmful refusals from <strong>98% to 0%</strong> in ~6.6 seconds
                        with zero retraining and minimal capability drift.
                    </p>
                    <ul class="source-points">
                        <li>Dense-model recipes break on mixed quantization and MoE layouts: <code>o_proj</code> is 8-bit <code>affine</code> while expert <code>down_proj</code> is 3D-packed 4-bit <code>mxfp4</code> with <code>bfloat16</code> residual biases. Orthogonalizes weights and biases one expert at a time in <code>float32</code>, then requantizes to original formats (<code>&alpha;=0.0</code> round-trip noise: <code>+0.0069</code> PPL, <code>0.00196</code> KL).</li>
                        <li>Probing across all 24 layers found linear separability hitting <code>AUROC = 0.9999&ndash;1.0000</code> in L12&ndash;L16 with a sharp phase transition at <code>&alpha;=1.65</code>. With L2 norm preservation on <code>o_proj</code> and <code>down_proj</code>, held-out refusals drop <strong>49/50 &rarr; 0/50</strong> (<code>0/25</code> harmless false refusals), mean full-vocab KL stays <strong>0.0557</strong>, and the 30-Q core benchmark holds <strong>29/30</strong> (29/29 non-truncated).</li>
                        <li>Rejected <code>embed_tokens</code> ablation after continuous KL gating caught a 5.2&times; drift spike (<code>0.045 &rarr; 0.234</code>), and measured the hidden trade-off on 5 false-premise calibration prompts: suppressing safety refusals also reduces epistemic pushback on unknowable facts (<strong>2/5 &rarr; 1/5</strong>).</li>
                    </ul>
                    <div class="entry-footer">
                        <div class="read-actions">
                            <a class="text-link" href="https://github.com/codesss009/gpt-abliterate" target="_blank" rel="noopener noreferrer">GitHub &#8599;</a>
                            <a class="text-link" href="https://codesss009.github.io/gpt-abliterate/interactive/explorer.html" target="_blank" rel="noopener noreferrer">Interactive Explorer &#8599;</a>
                        </div>
                        <div class="tag-list">
                            <span class="tag">Python</span>
                            <span class="tag">MLX</span>
                            <span class="tag">MoE</span>
                            <span class="tag">MXFP4</span>
                            <span class="tag">Interpretability</span>
                        </div>
                    </div>
                </article>

                <article id="kyl" class="entry-item">
                    <div class="post-meta">
                        <span>Computer Vision · Python · 2026</span>
                    </div>
                    <h2><a href="https://github.com/codesss009/kyl" target="_blank" rel="noopener noreferrer">kyl<span class="source-sub">Know Your Lens</span></a></h2>
                    <p class="entry-summary">
                        Estimates your eyeglass prescription (diopters) from a phone photo taken through
                        a checkerboard pattern. Combines basic thin-lens physics with a fine-tuned vision
                        model so a quick crop gives a realistic reading.
                    </p>
                    <ul class="source-points">
                        <li>Naive neural networks get fooled when photos are resized to <code>224&times;224</code>, losing the magnification that actually reveals lens strength. <code>kyl</code> calibrates pixel scale against an unlensed reference crop first, using chessboard corners with a 2D FFT fallback for blurry or glary shots.</li>
                        <li>Trained <code>ConvNeXt-Tiny</code> on 2,500 synthetic checkerboard images with realistic phone-camera artifacts (glare, blur, tilt, and uneven crops) so the model learns actual optical distortion instead of memorizing edges.</li>
                        <li>Every run prints both the model estimate and a direct physics check side by side: <strong>~0.10 D</strong> error on held-out synthetic tests, and within <strong>0.19&ndash;0.32 D</strong> of the physics check on real iPhone photos (-3 D to -4.25 D lenses).</li>
                    </ul>
                    <div class="entry-footer">
                        <div class="read-actions">
                            <a class="text-link" href="https://github.com/codesss009/kyl" target="_blank" rel="noopener noreferrer">GitHub &#8599;</a>
                            <a class="text-link" href="https://github.com/codesss009/kyl/releases/tag/v1.0.0" target="_blank" rel="noopener noreferrer">Model Weights &#8599;</a>
                        </div>
                        <div class="tag-list">
                            <span class="tag">Python</span>
                            <span class="tag">PyTorch</span>
                            <span class="tag">ConvNeXt-Tiny</span>
                            <span class="tag">OpenCV</span>
                            <span class="tag">MIT</span>
                        </div>
                    </div>
                </article>

                <article id="agent-kit" class="entry-item">
                    <div class="post-meta">
                        <span>AI Agents · Python · 2026</span>
                    </div>
                    <h2><a href="https://agent-kit-web.netlify.app/" target="_blank" rel="noopener noreferrer">agent-kit<span class="source-sub">music-agent</span></a></h2>
                    <p class="entry-summary">
                        A home for practical, local-first AI agents that automate everyday macOS workflows
                        without handing over full control. Its flagship agent, <code>music-agent</code>,
                        sorts your Apple Music favourites into clean subgenre tags and playlists.
                    </p>
                    <ul class="source-points">
                        <li>Keeps the LLM out of the fragile parts: plain scripts export your library and write changes back to Music.app, while the agent only researches subgenres, caches lookups in SQLite, and validates every label against your allowed list.</li>
                        <li>Built to be safe on a real library—supports <code>--dry-run</code> previews, backs up existing tags before writing, only adds tracks to playlists (never deletes), and blocks destructive <code>osascript</code> calls with a safety hook.</li>
                        <li>Requires zero third-party Python packages, includes a lightweight local web review UI, and ships a reusable template plus CI tests for adding new agents.</li>
                    </ul>
                    <div class="entry-footer">
                        <div class="read-actions">
                            <a class="text-link" href="https://github.com/codesss009/agent-kit" target="_blank" rel="noopener noreferrer">GitHub &#8599;</a>
                            <a class="text-link" href="https://github.com/codesss009/agent-kit/tree/main/agents/music-agent" target="_blank" rel="noopener noreferrer">music-agent &#8599;</a>
                        </div>
                        <div class="tag-list">
                            <span class="tag">Python</span>
                            <span class="tag">SQLite</span>
                            <span class="tag">macOS</span>
                            <span class="tag">AI Agents</span>
                            <span class="tag">MIT</span>
                        </div>
                    </div>
                </article>
            </div>

            <section class="utilities-section" aria-label="Native macOS Utilities">
                <span class="section-title">Utilities · Native macOS</span>
                <div class="utilities-list">
                    <article class="utility-item">
                        <div class="utility-header">
                            <h3><a href="https://agent-kit-web.netlify.app/#token-bar" target="_blank" rel="noopener noreferrer">token-bar</a></h3>
                            <span class="utility-stack">Objective-C · macOS 14+</span>
                        </div>
                        <p class="utility-summary">
                            A tiny macOS menu bar widget that shows your daily AI token usage, cache hits,
                            cost, and remaining quota across Antigravity and OpenCode. Reads local logs
                            directly with zero LLM tokens spent.
                        </p>
                        <a class="text-link" href="https://github.com/codesss009/agent-kit/tree/main/utilities/token-bar" target="_blank" rel="noopener noreferrer">View on GitHub &#8599;</a>
                    </article>

                    <article class="utility-item">
                        <div class="utility-header">
                            <h3><a href="https://github.com/codesss009/clean-thy-mac" target="_blank" rel="noopener noreferrer">clean-thy-mac</a></h3>
                            <span class="utility-stack">Swift 6 · macOS 14+</span>
                        </div>
                        <p class="utility-summary">
                            A ~2 MB native macOS app that finds Xcode caches, old installers, and leftover
                            app bloat, then waits for your approval before moving anything to Trash.
                            Built-in safeguards keep personal files untouched, with zero telemetry.
                        </p>
                        <a class="text-link" href="https://github.com/codesss009/clean-thy-mac" target="_blank" rel="noopener noreferrer">View on GitHub &#8599;</a>
                    </article>
                </div>
            </section>
        </div>"""

    (os_out / "index.html").write_text(
        render_page(
            title="Open Source — Sarath Chennu",
            description="Open-source software, ML pipelines, local-first AI agents, and native macOS utilities by Sarath Chennu.",
            active_nav="open-source",
            depth=1,
            body_html=index_body,
        ),
        encoding="utf-8",
    )


def copy_static_content(out_dir: Path) -> None:
    """Copy root static files and directories into the output directory."""
    for src_file in STATIC_FILES:
        if src_file.exists():
            shutil.copy2(src_file, out_dir / src_file.name)

    for src_dir in STATIC_DIRS:
        if src_dir.exists():
            dst_dir = out_dir / src_dir.name
            shutil.copytree(src_dir, dst_dir, dirs_exist_ok=True)


def check_links(out_dir: Path) -> list[str]:
    """Verify every relative href/src in built HTML resolves within out_dir."""
    errors: list[str] = []
    root = out_dir.resolve()

    for html_file in sorted(out_dir.rglob("*.html")):
        parser = LinkExtractor()
        parser.feed(html_file.read_text(encoding="utf-8"))
        for raw_target in parser.targets:
            if raw_target.startswith(("http://", "https://", "mailto:", "tel:", "data:", "#")):
                continue
            clean = raw_target.split("#", 1)[0].split("?", 1)[0]
            if not clean:
                continue
            resolved = (html_file.parent / clean).resolve()
            if root not in resolved.parents and resolved != root:
                errors.append(f"{html_file.relative_to(out_dir)}: path escapes site root -> {raw_target}")
                continue
            if resolved.is_dir():
                if not (resolved / "index.html").exists():
                    errors.append(f"{html_file.relative_to(out_dir)}: missing index.html for {raw_target}")
            elif not resolved.exists():
                errors.append(f"{html_file.relative_to(out_dir)}: broken link -> {raw_target}")
    return errors


def build_site(out_dir: Path, strict: bool, check: bool) -> None:
    """Build the full static site into out_dir."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    copy_static_content(out_dir)

    md = markdown.Markdown(extensions=["fenced_code", "tables", "sane_lists"])
    posts = build_blogs(out_dir, md, strict=strict)
    sync_homepage_writing(out_dir, posts)
    build_open_source(out_dir)

    print(f"Built {out_dir}/ ({len(posts)} blog post(s), open-source page)")

    if check:
        errors = check_links(out_dir)
        if errors:
            print("Link verification failed:", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            sys.exit(1)
        print("Link verification passed (0 broken local links)")


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    """Disable browser caching so local previews always show the latest build."""

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve_site(out_dir: Path, port: int) -> None:
    """Serve the built directory locally for preview."""
    handler = functools.partial(NoCacheHandler, directory=str(out_dir))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"Serving {out_dir}/ at http://127.0.0.1:{port} (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build sar.ath static site")
    parser.add_argument("--out", default="_site", help="Output directory (default: _site)")
    parser.add_argument("--strict", action="store_true", help="Fail if frontmatter title or date is missing")
    parser.add_argument("--check", action="store_true", help="Validate all local href/src links in built HTML")
    parser.add_argument("--serve", action="store_true", help="Build and start a local HTTP server")
    parser.add_argument("--port", type=int, default=8000, help="Port for --serve (default: 8000)")
    args = parser.parse_args()

    out_dir = Path(args.out)
    build_site(out_dir, strict=args.strict, check=args.check or args.serve)
    if args.serve:
        serve_site(out_dir, args.port)


if __name__ == "__main__":
    main()
