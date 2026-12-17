import seaborn as sns
import matplotlib.pyplot as plt
import betterbeeswarm

# --- Tips dataset (N = 244) ---
tips = sns.load_dataset("tips")

# Default (native Seaborn gutters)
betterbeeswarm.uninstall()
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", hue="size", alpha=0.7, palette="viridis")
plt.tight_layout()
plt.savefig("examples/native_beeswarm.png", dpi=200)
plt.close()
betterbeeswarm.install()

# overflow='shrink'
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", hue="size", alpha=0.7, palette="viridis", overflow="shrink")
plt.tight_layout()
plt.savefig("examples/betterbeeswarm_shrink.png", dpi=200)
plt.close()

# overflow='compress'
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", hue="size", alpha=0.7, palette="viridis", overflow="compress")
plt.tight_layout()
plt.savefig("examples/betterbeeswarm_compress.png", dpi=200)
plt.close()

# overflow='quasirandom'
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", hue="size", alpha=0.7, palette="viridis", overflow="quasirandom")
plt.tight_layout()
plt.savefig("examples/betterbeeswarm_quasirandom.png", dpi=200)
plt.close()

# overflow='random'
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", hue="size", alpha=0.7, palette="viridis", overflow="random", random_state=42)
plt.tight_layout()
plt.savefig("examples/betterbeeswarm_random.png", dpi=200)
plt.close()

# --- Large dataset: Diamonds (N = 3,000 sample) ---
diamonds = sns.load_dataset("diamonds").sample(3000, random_state=42)

# Default (native Seaborn gutters)
betterbeeswarm.uninstall()
plt.figure(figsize=(5.5, 4))
sns.swarmplot(data=diamonds, x="cut", y="price", hue="cut", size=2, alpha=0.6, legend=False)
plt.tight_layout()
plt.savefig("examples/diamonds_native.png", dpi=200)
plt.close()
betterbeeswarm.install()

for mode in ("shrink", "compress", "quasirandom", "random"):
    plt.figure(figsize=(5.5, 4))
    kw = {"random_state": 42} if mode == "random" else {}
    sns.swarmplot(data=diamonds, x="cut", y="price", hue="cut", size=2, alpha=0.6, legend=False, overflow=mode, **kw)
    plt.tight_layout()
    plt.savefig(f"examples/diamonds_{mode}.png", dpi=200)
    plt.close()

# --- Categorical plot (catplot) ---
sns.catplot(
    data=tips, kind="swarm", x="time", y="total_bill", hue="sex",
    col="day", aspect=0.6, height=2.5, alpha=0.7, size=5, overflow="shrink",
)
plt.savefig("examples/betterbeeswarm_cat.png", dpi=200)
plt.close()

# --- Matplotlib wireframe customization ---
plt.figure(figsize=(4, 4))
sns.swarmplot(data=tips, x="size", y="total_bill", size=5, overflow="shrink")
plt.setp(plt.gca().collections, edgecolor="black", linewidth=0.5)
for collection in plt.gca().collections:
    collection.set_edgecolor((0, 0, 0, 1))
    collection.set_facecolor((1, 1, 1, 0))
plt.tight_layout()
plt.savefig("examples/betterbeeswarm_shrink_wireframe.png", dpi=200)
plt.close()

# --- Hero before/after banner (300 DPI) ---
fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.0), sharey=True)
hero_specs = [
    ("gutters", "Before: Seaborn default (gutters)"),
    ("shrink", 'After: overflow="shrink"'),
    ("quasirandom", 'After: overflow="quasirandom"'),
]
for ax, (mode, title) in zip(axes, hero_specs):
    sns.swarmplot(
        data=diamonds, x="cut", y="price", hue="cut",
        size=1.8, alpha=0.6, legend=False, overflow=mode, ax=ax,
    )
    ax.set_title(title, fontsize=10.5, fontweight="bold", pad=6)
    ax.set_xlabel("")
    ax.tick_params(axis="both", labelsize=8.5)
    sns.despine(ax=ax)
axes[0].set_ylabel("price", fontsize=9.5)
plt.tight_layout(w_pad=1.2)
fig.savefig("examples/hero_before_after.png", dpi=300, bbox_inches="tight")
plt.close(fig)
