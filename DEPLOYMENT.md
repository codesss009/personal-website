# Deployment & Rollback Runbook (`sar.ath`)

## Architecture Overview

`main` is **source-only** (`index.html`, `work/`, `assets/`, `content/blogs/*.md`, `content/reads/*.md`, `scripts/`).
GitHub Actions builds the full static site into `_site/` using `scripts/build_site.py` and deploys that artifact directly to GitHub Pages via `actions/deploy-pages@v4`—with **no bot commits pushed back to `main`**.

---

## Local Preview & Verification

```bash
# One-time setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Build + check for broken links + start local server at http://127.0.0.1:8000
python3 scripts/build_site.py --serve
```

Strict CI validation check (validates frontmatter + all local links):

```bash
python3 scripts/build_site.py --out _site --strict --check
```

---

## Standard Release Workflow

1. Create a branch for changes (new blog post, must-read, or styling update):
   ```bash
   git checkout -b feat/my-update
   ```
2. Preview locally with `python3 scripts/build_site.py --serve`.
3. Push the branch and open a Pull Request to `main`.
   - The `build` job in `.github/workflows/deploy.yml` runs automatically on PRs to catch missing frontmatter or broken links before merge.
4. Merge to `main` → GitHub Actions builds `_site/` and deploys to `sar.ath` in ~45 seconds.
5. (Recommended) Tag notable releases so you have named rollback checkpoints:
   ```bash
   git tag v1.1-a24-redesign
   git push origin v1.1-a24-redesign
   ```

---

## Rollback Strategy (3 Tiers)

### Tier 1 — Instant Tag/Commit Rollback via `workflow_dispatch` (~45s, zero git changes)
Use this when you want `sar.ath` immediately restored to a previous tag or commit (including the pre-redesign baseline `v1.0-pre-redesign`) without altering `main`:

```bash
# Via GitHub CLI
gh workflow run deploy.yml -f ref=v1.0-pre-redesign
```
Or in GitHub UI: **Actions → Build and Deploy sar.ath → Run workflow → enter tag/SHA in `ref`**.

### Tier 2 — GitHub Actions Re-run (~30s)
In GitHub UI under **Actions → Build and Deploy sar.ath**, open the previous green deployment run and click **Re-run all jobs**.

### Tier 3 — Permanent Git Revert on `main` (~1–2 min)
Once verified, revert the offending commit cleanly on `main`:

```bash
git checkout main
git pull origin main
git revert <bad-commit-sha>
git push origin main
```
GitHub Actions automatically rebuilds `_site/` from the reverted commit and redeploys.

---

## DNS & Custom Domain (`sar.ath` on Namecheap)

- **A Records (`@`)**: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
- **CNAME (`www`)**: `codesss009.github.io.`
- **GitHub Settings → Pages**: Source set to **GitHub Actions**, Custom domain `sar.ath`, **Enforce HTTPS** enabled.
