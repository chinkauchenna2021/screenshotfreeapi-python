# Publishing screenshotfreeapi to PyPI

Step-by-step guide for maintainers releasing a new version of the `screenshotfreeapi` Python SDK.

---

## Prerequisites

1. **PyPI account** — create one at [https://pypi.org/account/register/](https://pypi.org/account/register/)
2. **TestPyPI account** — create one at [https://test.pypi.org/account/register/](https://test.pypi.org/account/register/) (separate from PyPI)
3. **Build tools**

   ```bash
   pip install build twine
   ```

4. You must be listed as a **maintainer** on the PyPI project page for `screenshotfreeapi`.

---

## Step 1 — Update the version

Bump the version in **two** places:

**`pyproject.toml`**
```toml
[project]
version = "1.2.3"   # ← update here
```

**`screenshotfreeapi/__init__.py`**
```python
__version__ = "1.2.3"   # ← update here
```

Use [Semantic Versioning](https://semver.org/):
- **PATCH** (`1.0.x`) — bug fixes, no API changes
- **MINOR** (`1.x.0`) — new features, backward-compatible
- **MAJOR** (`x.0.0`) — breaking API changes

---

## Step 2 — Clean previous build artefacts

```bash
rm -rf dist/ build/ screenshotfreeapi.egg-info/
```

On Windows PowerShell:

```powershell
Remove-Item -Recurse -Force dist, build, screenshotfreeapi.egg-info -ErrorAction SilentlyContinue
```

---

## Step 3 — Build the distribution packages

```bash
python -m build
```

This produces two files inside `dist/`:

```
dist/
  screenshotfreeapi-1.2.3-py3-none-any.whl    ← wheel (preferred installer format)
  screenshotfreeapi-1.2.3.tar.gz              ← sdist (source distribution)
```

Verify the build is clean:

```bash
twine check dist/*
```

All checks must pass before uploading.

---

## Step 4 — Upload to TestPyPI first

Always validate on TestPyPI before the real index.

```bash
python -m twine upload --repository testpypi dist/*
```

You will be prompted for your TestPyPI username and password (or use an API token — see Step 9).

---

## Step 5 — Install from TestPyPI to verify

```bash
pip install \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  screenshotfreeapi==1.2.3
```

The `--extra-index-url` fallback is needed because TestPyPI does not host all
transitive dependencies (there are none here, but it is good practice).

Run a quick smoke test:

```python
import screenshotfreeapi
print(screenshotfreeapi.__version__)   # should print "1.2.3"

from screenshotfreeapi import ScreenshotFreeAPIClient, ScreenshotFreeAPIError
print("Import OK")
```

---

## Step 6 — Upload to PyPI (production)

When TestPyPI looks good:

```bash
python -m twine upload dist/*
```

You will be prompted for your PyPI credentials (or use an API token — recommended; see Step 9).

---

## Step 7 — Verify the live package

```bash
pip install screenshotfreeapi==1.2.3
python -c "import screenshotfreeapi; print(screenshotfreeapi.__version__)"
```

Check the PyPI page: [https://pypi.org/project/screenshotfreeapi/](https://pypi.org/project/screenshotfreeapi/)

---

## Step 8 — Create a GitHub Release and tag

```bash
git tag -a v1.2.3 -m "Release v1.2.3"
git push origin v1.2.3
```

Then create a GitHub Release:
1. Go to **Releases → Draft a new release**
2. Choose the tag `v1.2.3`
3. Title: `v1.2.3`
4. Write release notes (what changed, bug fixes, new features)
5. Attach the wheel and sdist from `dist/` as binary assets
6. Publish

---

## Step 9 — Trusted Publisher setup (OIDC via GitHub Actions)

Trusted Publishers allow GitHub Actions to publish to PyPI **without storing
a password or API token** in GitHub Secrets.  It is the recommended approach.

### 9.1 Configure Trusted Publisher on PyPI

1. Log in to [https://pypi.org](https://pypi.org)
2. Go to your account → **Your projects** → `screenshotfreeapi` → **Manage** →
   **Publishing** → **Add a new publisher**
3. Fill in:
   - **Publisher:** GitHub Actions
   - **Owner:** `screenshotfreeapi` (your GitHub org / user)
   - **Repository:** `screenshotfreeapi-python`
   - **Workflow filename:** `publish.yml`
   - **Environment name:** `pypi` (optional but recommended for branch protection)
4. Click **Add**

### 9.2 Create the GitHub Actions workflow

Create `.github/workflows/publish.yml` in the repository:

```yaml
name: Publish to PyPI

on:
  release:
    types: [published]   # triggers when you publish a GitHub Release

jobs:
  build:
    name: Build distribution
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install build tool
        run: pip install build

      - name: Build wheel and sdist
        run: python -m build

      - name: Upload dist artefacts
        uses: actions/upload-artifact@v4
        with:
          name: dist
          path: dist/

  publish-pypi:
    name: Publish to PyPI
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: pypi
      url: https://pypi.org/p/screenshotfreeapi
    permissions:
      id-token: write   # required for OIDC Trusted Publisher

    steps:
      - name: Download dist artefacts
        uses: actions/download-artifact@v4
        with:
          name: dist
          path: dist/

      - name: Publish to PyPI
        uses: pypa/gh-action-pypi-publish@release/v1
```

With this in place, every GitHub Release automatically builds and publishes
to PyPI — no secrets needed.

---

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `twine check` fails with "Missing metadata" | `pyproject.toml` is missing required fields | Ensure `name`, `version`, `description`, `readme`, `requires-python`, `license` are all present |
| `403 Forbidden` on upload | Wrong credentials, or not a project maintainer | Log in to PyPI, verify you are listed as a maintainer under **Manage → Collaborators** |
| `400 File already exists` on PyPI | You tried to upload the same version twice | Bump the version — PyPI does not allow re-uploading over an existing release |
| `Invalid distribution` | Build artefact is corrupted | Delete `dist/` and re-run `python -m build` |
| TestPyPI package not found by pip | TestPyPI and PyPI are separate indices | Always pass `--index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/` |
| OIDC action fails: "audience mismatch" | GitHub Actions `id-token: write` permission missing | Add `permissions: id-token: write` to the job that runs `pypa/gh-action-pypi-publish` |
| Import errors after install | Old `.egg-info` or stale `__pycache__` | `pip install --force-reinstall screenshotfreeapi==X.Y.Z` |
| Wrong version reported by `__version__` | Forgot to update `screenshotfreeapi/__init__.py` | Keep `__version__` in sync with `pyproject.toml` — both must match |
