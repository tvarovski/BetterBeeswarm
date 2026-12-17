# BetterBeeswarm

[![Tests](https://github.com/tvarovski/BetterBeeswarm/actions/workflows/tests.yml/badge.svg)](https://github.com/tvarovski/BetterBeeswarm/actions/workflows/tests.yml)
[![PyPI version](https://img.shields.io/pypi/v/betterbeeswarm.svg)](https://pypi.org/project/betterbeeswarm/)
[![Python versions](https://img.shields.io/pypi/pyversions/betterbeeswarm.svg)](https://pypi.org/project/betterbeeswarm/)
[![License: MIT](https://img.shields.io/github/license/tvarovski/BetterBeeswarm.svg)](https://github.com/tvarovski/BetterBeeswarm/blob/main/LICENSE)

A drop-in enhancement for Seaborn's `Beeswarm` (`swarmplot` and `catplot(..., kind="swarm")`) that replaces overflowing gutter piles with configurable overflow strategies and a much faster layout engine.

<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/hero_before_after.png" width="100%" alt="Before and after comparison of Seaborn default swarmplot gutters versus BetterBeeswarm shrink and quasirandom modes on the diamonds dataset">
</p>

## Quickstart

```bash
pip install --upgrade betterbeeswarm
```

```python
import seaborn as sns
import betterbeeswarm

sns.swarmplot(data=df, x="group", y="value", overflow="quasirandom")  # or "shrink", "compress", "random"
```

## Why BetterBeeswarm?

If you have used Seaborn's `swarmplot` on dense datasets, you have likely run into:

> `UserWarning: X.X% of the points cannot be placed; you may want to decrease the size of the markers or use stripplot.`

BetterBeeswarm is a one-line drop-in fix for three common `sns.swarmplot` and `sns.catplot(kind="swarm")` issues:
- **No more gutter walls or overflow warnings:** Instead of piling overflowing points onto vertical border lines ("gutters"), choose `overflow="shrink"`, `"compress"`, `"quasirandom"`, or `"random"`.
- **Quasirandom beeswarms in Seaborn (like R's `ggbeeswarm` / `vipor`):** `overflow="quasirandom"` distributes dense categories along a smooth KDE envelope using a deterministic Van der Corput sequence (`bw_adjust` supported), while leaving sparse categories as exact beeswarms.
- **Faster on large datasets:** Replaces Seaborn's quadratic beeswarm loop with a 1D forbidden-interval engine—running **~7×–32× faster** on dense datasets (even when keeping the default `overflow="gutters"` mode).

## Overflow Modes

When calling `sns.swarmplot(...)` or `sns.catplot(..., kind="swarm")`, pass `overflow` set to `'gutters'` (default), `'shrink'`, `'compress'`, `'quasirandom'`, or `'random'`.

Overflow handling is applied **per category** and only triggers when a category exceeds its allotted width—sparse categories that fit naturally remain untouched as exact beeswarms across all modes.

| Mode | When to use it |
| --- | --- |
| `gutters` | Keep Seaborn's default behavior (clamp overflowing points to the edges), accelerated by the faster engine. |
| `shrink` | Avoid gutters by shrinking packing spacing via binary search until all points fit while preserving distribution shape. |
| `compress` | Faster 1-pass alternative to `shrink`: computes the natural beeswarm once and scales horizontal offsets to fit. |
| `quasirandom` | Best for large/dense datasets (`N > 1,000`): switches overflowing categories to a fast `O(N)` KDE + Van der Corput violin-like layout (supports `bw_adjust`, default `1.0`). |
| `random` | Randomly re-place overflowing points inside bounds (supports `random_state=<int>` for reproducibility). |

Patching happens strictly in memory for the current Python session (no files in your Seaborn installation are modified) and can be toggled anytime with `betterbeeswarm.install()` and `betterbeeswarm.uninstall()`.

## Performance Summary

End-to-end plot + draw time measured on a standard desktop CPU (Python 3.12, Seaborn 0.13.2) for both the `tips` dataset (`N = 244`) and a 3,000-row sample of `diamonds` (`N = 3,000`):

| Mode | `tips` (`N = 244`) | `diamonds` (`N = 3,000`) | Speedup on `diamonds` vs. native Seaborn |
| --- | ---: | ---: | ---: |
| Seaborn (without BetterBeeswarm) | ~0.44 s | ~10.62 s | 1.0× |
| `overflow="gutters"` | ~0.20 s | ~0.57 s | ~19× |
| `overflow="shrink"` | ~0.28 s | ~1.54 s | ~7× |
| `overflow="compress"` | ~0.24 s | ~0.79 s | ~13× |
| `overflow="quasirandom"` | ~0.21 s | ~0.33 s | ~32× |
| `overflow="random"` | ~0.19 s | ~0.61 s | ~17× |

---

## Examples: Standard Dataset (`tips`, `N = 244`)

### Default (`overflow="gutters"` / Seaborn without BetterBeeswarm)
When Seaborn's built-in `Beeswarm` runs out of space, overflowing points pile up along the gutters (~0.44 s in Seaborn without BetterBeeswarm; ~0.20 s with BetterBeeswarm's `overflow="gutters"`):

```python
import seaborn as sns
import matplotlib.pyplot as plt

tips = sns.load_dataset("tips")
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", hue="size", alpha=0.7, palette="viridis")
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/native_beeswarm.png" width="450">
</p>

### Shrink (`overflow="shrink"`)
Shrinks packing spacing via binary search until no points fall into the gutters (~0.28 s):

```python
import seaborn as sns
import betterbeeswarm
import matplotlib.pyplot as plt

tips = sns.load_dataset("tips")
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", hue="size", alpha=0.7, palette="viridis", overflow="shrink")
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/betterbeeswarm_shrink.png" width="450">
</p>

### Compress (`overflow="compress"`)
Single-pass beeswarm with proportional horizontal scaling to fit within bounds (~0.24 s):

```python
import seaborn as sns
import betterbeeswarm
import matplotlib.pyplot as plt

tips = sns.load_dataset("tips")
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", hue="size", alpha=0.7, palette="viridis", overflow="compress")
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/betterbeeswarm_compress.png" width="450">
</p>

### Quasirandom (`overflow="quasirandom"`)
Leaves sparse categories as exact beeswarms and lays out overflowing categories along a smooth KDE envelope using a deterministic Van der Corput sequence (~0.21 s; adjust smoothness with `bw_adjust`):

```python
import seaborn as sns
import betterbeeswarm
import matplotlib.pyplot as plt

tips = sns.load_dataset("tips")
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", hue="size", alpha=0.7, palette="viridis", overflow="quasirandom")
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/betterbeeswarm_quasirandom.png" width="450">
</p>

### Random (`overflow="random"`)
Randomly re-places overflowing points inside bounds; pass `random_state` for reproducible plots (~0.19 s):

```python
import seaborn as sns
import betterbeeswarm
import matplotlib.pyplot as plt

tips = sns.load_dataset("tips")
plt.figure(figsize=(4, 4))
sns.swarmplot(
    data=tips, x="size", y="total_bill", hue="size",
    alpha=0.7, palette="viridis", overflow="random", random_state=42
)
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/betterbeeswarm_random.png" width="450">
</p>

---

## Examples: Large Dataset (`diamonds`, `N = 3,000`)

All large-dataset examples below use standard Seaborn default colors on a 3,000-row sample of `diamonds` (`Ideal`: 1,176 pts, `Premium`: 788, `Very Good`: 652, `Good`: 289, `Fair`: 95). Notice that `Fair` fits naturally without overflowing and stays an exact beeswarm in every mode.

### Default (`overflow="gutters"` / Seaborn without BetterBeeswarm)
Takes **~10.62 s** in Seaborn without BetterBeeswarm (**~0.57 s** with BetterBeeswarm's `overflow="gutters"`) and leaves dense gutter bars along the edges of the larger categories:

```python
import seaborn as sns
import matplotlib.pyplot as plt

diamonds = sns.load_dataset("diamonds").sample(3000, random_state=42)
plt.figure(figsize=(5.5, 4))
sns.swarmplot(data=diamonds, x="cut", y="price", hue="cut", size=2, alpha=0.6, legend=False)
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/diamonds_native.png" width="520">
</p>

### Shrink (`overflow="shrink"`)
Eliminates all gutters while preserving distribution shape (**~1.54 s** — ~7× faster than native Seaborn):

```python
import seaborn as sns
import betterbeeswarm
import matplotlib.pyplot as plt

diamonds = sns.load_dataset("diamonds").sample(3000, random_state=42)
plt.figure(figsize=(5.5, 4))
sns.swarmplot(data=diamonds, x="cut", y="price", hue="cut", size=2, alpha=0.6, legend=False, overflow="shrink")
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/diamonds_shrink.png" width="520">
</p>

### Compress (`overflow="compress"`)
Single-pass horizontal squash — roughly twice as fast as `shrink` (**~0.79 s** — ~13× faster than native Seaborn):

```python
import seaborn as sns
import betterbeeswarm
import matplotlib.pyplot as plt

diamonds = sns.load_dataset("diamonds").sample(3000, random_state=42)
plt.figure(figsize=(5.5, 4))
sns.swarmplot(data=diamonds, x="cut", y="price", hue="cut", size=2, alpha=0.6, legend=False, overflow="compress")
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/diamonds_compress.png" width="520">
</p>

### Quasirandom (`overflow="quasirandom"`)
Fastest and smoothest option for large datasets (**~0.33 s** — ~32× faster than native Seaborn), revealing subtle features like the price dip near 1,500 while keeping `Fair` as an exact beeswarm:

```python
import seaborn as sns
import betterbeeswarm
import matplotlib.pyplot as plt

diamonds = sns.load_dataset("diamonds").sample(3000, random_state=42)
plt.figure(figsize=(5.5, 4))
sns.swarmplot(data=diamonds, x="cut", y="price", hue="cut", size=2, alpha=0.6, legend=False, overflow="quasirandom")
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/diamonds_quasirandom.png" width="520">
</p>

### Random (`overflow="random"`)
Re-places only overflowing points randomly within bounds (**~0.61 s** — ~17× faster than native Seaborn):

```python
import seaborn as sns
import betterbeeswarm
import matplotlib.pyplot as plt

diamonds = sns.load_dataset("diamonds").sample(3000, random_state=42)
plt.figure(figsize=(5.5, 4))
sns.swarmplot(
    data=diamonds, x="cut", y="price", hue="cut",
    size=2, alpha=0.6, legend=False, overflow="random", random_state=42
)
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/diamonds_random.png" width="520">
</p>

---

## More Examples

### Categorical Plots (`catplot`)
`BetterBeeswarm` works seamlessly with `sns.catplot(..., kind="swarm")`:

```python
import seaborn as sns
import betterbeeswarm

tips = sns.load_dataset("tips")
sns.catplot(
    data=tips, kind="swarm",
    x="time", y="total_bill", hue="sex", col="day",
    aspect=0.6, height=2.5, alpha=0.7, size=5, overflow="shrink"
)
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/betterbeeswarm_cat.png">
</p>

### Wireframe Styling with Matplotlib
Customize the resulting collections with standard `matplotlib` styling, such as hollow wireframe markers:

```python
import seaborn as sns
import betterbeeswarm
import matplotlib.pyplot as plt

tips = sns.load_dataset("tips")
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", size=5, overflow="shrink")
plt.setp(plt.gca().collections, edgecolor="black", linewidth=0.5)
for collection in plt.gca().collections:
    collection.set_edgecolor((0, 0, 0, 1))
    collection.set_facecolor((1, 1, 1, 0))
```
<p align="center">
    <img src="https://raw.githubusercontent.com/tvarovski/BetterBeeswarm/main/examples/betterbeeswarm_shrink_wireframe.png" width="450">
</p>
