# Changelog

All notable changes to BetterBeeswarm are documented in this file.

## [1.0.1]

### Added
- 300-DPI before/after hero banner, Quickstart, CI/PyPI/Python/License badges, and "Why BetterBeeswarm?" section in `README.md` (and PyPI project page).

### Fixed
- Pinned `pandas<2.2` and `numpy<2` in the legacy `seaborn==0.13.0` CI compatibility job and strengthened non-empty assertions in `tests/test_betterbeeswarm.py`.
- Cleaned up `.gitignore`.

## [1.0.0]

### Added
- Fast 1D forbidden-interval beeswarm layout engine with preallocated arrays, monotone sliding-window neighbor search, and plain `float64` coordinate transforms (7×–32× faster than Seaborn's built-in `swarmplot` on large datasets).
- Pixel-space early-abort binary search for `overflow="shrink"` with guaranteed termination and zero intermediate warning/print spam.
- `overflow="compress"`: single-pass global horizontal scaling preserving distribution silhouette.
- `overflow="quasirandom"`: hybrid pure-NumPy 1D Gaussian KDE + Van der Corput layout for large/dense datasets (keeps sparse categories as exact beeswarms), plus Seaborn-style `bw_adjust` parameter.
- Reproducible `random_state` support for `overflow="random"` using `np.random.default_rng`.
- Explicit `betterbeeswarm.install()` and `betterbeeswarm.uninstall()` helpers and `__version__`.
- Expanded unit test suite (16 tests) and CI compatibility matrix (Python 3.10–3.13 + pinned `seaborn==0.13.0`).
- Updated README with standard (`tips`) and large (`diamonds`) dataset examples and timing benchmarks.

### Changed
- Replaced copied Seaborn `swarmplot` and `_CategoricalPlotter.plot_swarms` internals with thin `ContextVar`-scoped wrappers for cleaner compatibility across Seaborn releases.
- Added PEP 517 `pyproject.toml`, `python_requires=">=3.10"`, `seaborn>=0.13`, and Markdown `long_description` in `setup.py`.

## [0.2.0]

### Added
- Configurable `overflow` parameter (`"gutters"`, `"shrink"`, `"random"`).
- Initial PyPI packaging and `catplot` support.
