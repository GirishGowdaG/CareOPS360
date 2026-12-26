# Reproducing the Windows environment

[pyproject.toml](../../pyproject.toml) declares package discovery, Python 3.13, direct dependencies and tool settings. The [lock](../../requirements-dev.lock) pins the resolved Windows versions, including transitive libraries. Install it before building offline to avoid an unpinned build environment. The lock pins versions only. It does not verify wheel hashes or promise cross-platform compatibility.

| Package | Tested version | Purpose |
|---|---|---|
| pydantic | 2.14.4 | Typed admission records |
| pydantic-settings | 2.16.4 | Settings and environment overrides |
| tzdata | 2026.6 | IANA timezone rules for Windows |
| setuptools / wheel | 84.2.1 / 0.48.0 | Build editable package |
| pytest / pytest-cov | 9.2.0 / 7.1.0 | Run tests and report coverage |
| coverage | 7.18.0 | Trace CLI subprocesses |
| Ruff | 0.17.8 | Lint and format |
| mypy | 2.5.0 | Check types |

For an intentional dependency refresh use a fresh, isolated Python 3.13 environment. Set $py to its interpreter. Install only the declared build tools and project extras, then regenerate the lock with the same freeze command used for this milestone.

```powershell
& $py -I -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: "setuptools>=77" wheel
& $py -I -m pip --isolated install --index-url https://pypi.org/simple --no-build-isolation -e '.[dev]'
& $py -m pip freeze --all --exclude pip --exclude careops360 | Set-Content -Encoding ascii requirements-dev.lock
```

Review for name==version lines only, verify a clean install and run all tests. The local editable package and bootstrap pip (tested 25.2) are excluded. Data generation, streaming, databases, ML and AI packages wait for the steps that need them.
