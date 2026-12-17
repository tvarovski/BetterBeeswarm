from contextvars import ContextVar
from functools import wraps
import warnings

import numpy as np
import seaborn as sns
import seaborn.categorical as _sns_cat
from seaborn.categorical import _get_transform_functions

_ORIG_BEESWARM = getattr(_sns_cat.Beeswarm, "_orig_beeswarm", _sns_cat.Beeswarm)
_ORIG_CATEGORICAL_PLOTTER = getattr(
    _sns_cat._CategoricalPlotter,
    "_orig_categorical_plotter",
    _sns_cat._CategoricalPlotter,
)
_ORIG_PLOT_SWARMS = _ORIG_CATEGORICAL_PLOTTER.plot_swarms
_ORIG_SWARMPLOT = getattr(_sns_cat.swarmplot, "_orig_swarmplot", _sns_cat.swarmplot)

_VALID_OVERFLOWS = ("gutters", "shrink", "random", "compress", "quasirandom")
_SWARM_CONFIG = ContextVar("_betterbeeswarm_config", default=None)


def _validate_overflow(overflow):
    if overflow not in _VALID_OVERFLOWS:
        valid = ", ".join(repr(m) for m in _VALID_OVERFLOWS)
        raise ValueError(f"overflow must be one of {valid}; got {overflow!r}")
    return overflow


def _validate_bw_adjust(bw_adjust):
    if (
        isinstance(bw_adjust, bool)
        or not isinstance(bw_adjust, (int, float, np.number))
        or not np.isfinite(bw_adjust)
        or bw_adjust <= 0
    ):
        raise ValueError(f"bw_adjust must be a positive finite number; got {bw_adjust!r}")
    return float(bw_adjust)


def _pop_swarm_config(kwargs, fallback=None):
    base = fallback if fallback is not None else {}
    overflow = _validate_overflow(kwargs.pop("overflow", base.get("overflow", "gutters")))
    random_state = kwargs.pop("random_state", base.get("random_state", None))
    bw_adjust = _validate_bw_adjust(kwargs.pop("bw_adjust", base.get("bw_adjust", 1.0)))
    return {
        "overflow": overflow,
        "random_state": random_state,
        "bw_adjust": bw_adjust,
    }


def _van_der_corput(n, base=2):
    """Return the first ``n`` terms of the deterministic Van der Corput sequence in (0, 1)."""
    if n <= 0:
        return np.empty(0, dtype=float)
    idx = np.arange(1, n + 1, dtype=np.int64)
    out = np.zeros(n, dtype=float)
    factor = 1.0 / base
    while np.any(idx > 0):
        out += factor * (idx % base)
        idx //= base
        factor /= base
    return out


def _kde_1d_density(y, bw_adjust=1.0, grid_size=512):
    """Fast pure-NumPy 1D Gaussian KDE evaluated at ``y``, normalized to max 1.0."""
    y = np.asarray(y, dtype=float)
    n = y.size
    if n <= 1:
        return np.ones(n, dtype=float)

    y_min = float(np.min(y))
    y_max = float(np.max(y))
    if y_max <= y_min:
        return np.ones(n, dtype=float)

    std = float(np.std(y, ddof=1))
    iqr = float(np.subtract(*np.percentile(y, [75, 25])))
    sigma = min(std, iqr / 1.34) if iqr > 0 else std
    if sigma <= 0:
        sigma = (y_max - y_min) / 4.0

    # Silverman's rule of thumb bandwidth scaled by bw_adjust
    bw = max(0.9 * sigma * (n ** (-0.2)) * bw_adjust, (y_max - y_min) * 1e-3)

    pad = 3.0 * bw
    edges = np.linspace(y_min - pad, y_max + pad, grid_size + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    hist, _ = np.histogram(y, bins=edges)
    dx = centers[1] - centers[0]

    k_half = int(np.ceil(4.0 * bw / dx))
    kx = np.arange(-k_half, k_half + 1, dtype=float) * dx
    kernel = np.exp(-0.5 * (kx / bw) ** 2)
    kernel /= kernel.sum()

    dens_grid = np.convolve(hist, kernel, mode="same")
    dens = np.interp(y, centers, dens_grid)
    dmax = float(np.max(dens))
    return dens / dmax if dmax > 0 else np.ones(n, dtype=float)


class Beeswarm(_ORIG_BEESWARM):
    """Modifies a scatterplot artist to show a beeswarm plot.

    Extends seaborn's ``Beeswarm`` with configurable ``overflow`` handling
    (``'gutters'``, ``'shrink'``, ``'random'``, ``'compress'``, ``'quasirandom'``)
    and a faster 1D forbidden-interval layout engine.
    """

    _is_betterbeeswarm = True
    _orig_beeswarm = _ORIG_BEESWARM

    def __init__(
        self,
        orient="x",
        width=0.8,
        warn_thresh=0.05,
        overflow=None,
        random_state=None,
        bw_adjust=None,
        shrink_tol=0.02,
        max_shrink_iter=12,
        pad=1.05,
    ):
        cfg = _SWARM_CONFIG.get() or {}
        if overflow is None:
            overflow = cfg.get("overflow", "gutters")
        if random_state is None:
            random_state = cfg.get("random_state", None)
        if bw_adjust is None:
            bw_adjust = cfg.get("bw_adjust", 1.0)

        super().__init__(orient=orient, width=width, warn_thresh=warn_thresh)

        self.overflow = _validate_overflow(overflow)
        self.bw_adjust = _validate_bw_adjust(bw_adjust)
        self.gutters = False
        self.shrink_tol = shrink_tol
        self.max_shrink_iter = max_shrink_iter
        self.pad = pad
        self.last_scale = 1.0
        self._rng = np.random.default_rng(random_state)

    def _gutter_bounds_px(self, ax, center, ref_val):
        """Return ``(low_px, high_px, t_fwd, t_inv)`` gutter bounds along the categorical axis."""
        t_fwd, t_inv = _get_transform_functions(ax, self.orient)
        half_width = self.width / 2
        low_data = t_inv(t_fwd(center) - half_width)
        high_data = t_inv(t_fwd(center) + half_width)

        if self.orient == "y":
            bounds_data = np.array([[ref_val, low_data], [ref_val, high_data]], dtype=float)
            bounds_px = ax.transData.transform(bounds_data)[:, 1]
        else:
            bounds_data = np.array([[low_data, ref_val], [high_data, ref_val]], dtype=float)
            bounds_px = ax.transData.transform(bounds_data)[:, 0]

        low_px = float(min(bounds_px[0], bounds_px[1]))
        high_px = float(max(bounds_px[0], bounds_px[1]))
        return low_px, high_px, t_fwd, t_inv

    def _layout_intervals(self, orig_xyr, bounds_px=None):
        """Place sorted points using 1D forbidden-interval union.

        For each point ``i`` at fixed value coordinate ``y_i``, any already-placed
        neighbor ``j`` within ``y_i - y_j < r_i + r_j`` forbids an open horizontal
        interval ``(x_j - dx, x_j + dx)``. The valid position closest to ``midline``
        is either ``midline`` itself (if uncovered) or one of the two endpoints of
        the single merged forbidden interval containing ``midline``.

        If ``bounds_px = (low_px, high_px)`` is given, layout aborts early on the
        first point placed outside the bounds and returns ``(swarm, True)``.
        """
        swarm = np.array(orig_xyr, dtype=float, copy=True)
        n = swarm.shape[0]
        if n <= 1:
            return swarm, False

        midline = float(swarm[0, 0])
        y = swarm[:, 1]
        r = swarm[:, 2]
        max_r = float(np.max(r))
        pad = self.pad

        low_px = high_px = None
        if bounds_px is not None:
            low_px, high_px = bounds_px
            if high_px <= low_px:
                return swarm, True
            if midline < low_px or midline > high_px:
                return swarm, True

        lo = 0
        window_limit = 2.0 * max_r
        for i in range(1, n):
            yi = y[i]
            ri = r[i]
            while lo < i and (yi - y[lo]) >= window_limit:
                lo += 1

            if lo == i:
                continue

            dy = yi - y[lo:i]
            rsum = ri + r[lo:i]
            mask = dy < rsum
            if not np.any(mask):
                continue

            nx = swarm[lo:i, 0][mask]
            dy_m = dy[mask]
            rsum_m = rsum[mask]
            dx = np.sqrt(np.maximum(rsum_m * rsum_m - dy_m * dy_m, 0.0)) * pad
            lefts = nx - dx
            rights = nx + dx

            # Fast path: midline itself is not covered by any forbidden interval
            if not np.any((lefts < midline) & (midline < rights)):
                continue

            # Sort forbidden intervals by left endpoint and find the connected
            # component (merged interval) covering midline.
            order = np.argsort(lefts)
            ls = lefts[order]
            rs = rights[order]

            comp_l = comp_r = None
            cur_l = float(ls[0])
            cur_r = float(rs[0])
            for k in range(1, ls.size):
                lk = float(ls[k])
                rk = float(rs[k])
                if lk <= cur_r:
                    if rk > cur_r:
                        cur_r = rk
                else:
                    if cur_l < midline < cur_r:
                        comp_l, comp_r = cur_l, cur_r
                        break
                    cur_l = lk
                    cur_r = rk
            if comp_l is None and cur_l < midline < cur_r:
                comp_l, comp_r = cur_l, cur_r

            if comp_l is None:
                continue

            dl = midline - comp_l
            dr = comp_r - midline
            if dl < dr or (dl == dr and (i & 1) == 1):
                best_x = comp_l
            else:
                best_x = comp_r

            swarm[i, 0] = best_x
            if low_px is not None and (best_x < low_px or best_x > high_px):
                return swarm, True

        return swarm, False

    def beeswarm(self, orig_xyr):
        """Adjust x position of points to avoid overlaps."""
        swarm, _ = self._layout_intervals(orig_xyr, bounds_px=None)
        return swarm

    def _shrink_beeswarm(self, orig_xyr_sorted, low_px, high_px):
        """Find the largest radius scale in [0, 1] that fits inside [low_px, high_px]."""
        span = high_px - low_px
        if span <= 0:
            self.last_scale = 0.0
            return orig_xyr_sorted.copy()

        # Tiny safety margin so floating-point round-trip back to data coords stays in bounds
        eps = 1e-7 * span
        bounds = (low_px + eps, high_px - eps)

        # Fast path: check unshrunk layout first (aborts early if it overflows)
        swarm, overflowed = self._layout_intervals(orig_xyr_sorted, bounds_px=bounds)
        if not overflowed:
            self.last_scale = 1.0
            return swarm

        # Binary search for the largest feasible radius scale
        lo, hi = 0.0, 1.0
        best_swarm = None
        best_scale = 0.0
        trial = orig_xyr_sorted.copy()
        base_radii = orig_xyr_sorted[:, 2]

        for _ in range(self.max_shrink_iter):
            mid = 0.5 * (lo + hi)
            trial[:, 2] = base_radii * mid
            cand, overflowed = self._layout_intervals(trial, bounds_px=bounds)
            if overflowed:
                hi = mid
            else:
                lo = mid
                best_swarm = cand
                best_scale = mid
                if (hi - lo) <= self.shrink_tol * max(lo, 1e-6):
                    break

        # Fallback backoff if the needed scale is below 2^-max_shrink_iter
        if best_swarm is None:
            scale = hi
            for _ in range(16):
                scale *= 0.5
                if scale < 1e-6:
                    break
                trial[:, 2] = base_radii * scale
                cand, overflowed = self._layout_intervals(trial, bounds_px=bounds)
                if not overflowed:
                    best_swarm = cand
                    best_scale = scale
                    break

        if best_swarm is None:
            # Extreme degenerate case: collapse onto midline so it always terminates cleanly
            best_swarm = orig_xyr_sorted.copy()
            best_swarm[:, 2] = 0.0
            best_scale = 0.0

        self.last_scale = best_scale
        return best_swarm

    def _compress_beeswarm(self, orig_xyr_sorted, low_px, high_px):
        """Run one unshrunk beeswarm pass and squash horizontal offsets if they overflow."""
        span = high_px - low_px
        if span <= 0:
            self.last_scale = 0.0
            return orig_xyr_sorted.copy()

        swarmed = self.beeswarm(orig_xyr_sorted)
        midline = float(orig_xyr_sorted[0, 0])
        dx = swarmed[:, 0] - midline

        eps = 1e-7 * span
        avail_left = max(0.0, midline - (low_px + eps))
        avail_right = max(0.0, (high_px - eps) - midline)
        max_left = float(np.max(-dx)) if dx.size else 0.0
        max_right = float(np.max(dx)) if dx.size else 0.0

        scale = 1.0
        if max_left > avail_left and max_left > 0:
            scale = min(scale, avail_left / max_left)
        if max_right > avail_right and max_right > 0:
            scale = min(scale, avail_right / max_right)

        if scale < 1.0:
            swarmed[:, 0] = midline + dx * scale
        self.last_scale = scale
        return swarmed

    def _quasirandom_beeswarm(self, orig_xyr_sorted, low_px, high_px):
        """Keep exact beeswarm when it fits; switch to O(N) KDE + Van der Corput on overflow."""
        span = high_px - low_px
        if span <= 0:
            self.last_scale = 0.0
            return orig_xyr_sorted.copy()

        eps = 1e-7 * span
        bounds = (low_px + eps, high_px - eps)

        # Fast path: sparse categories stay crisp exact beeswarms; dense categories abort immediately
        swarmed, overflowed = self._layout_intervals(orig_xyr_sorted, bounds_px=bounds)
        if not overflowed:
            self.last_scale = 1.0
            return swarmed

        out = orig_xyr_sorted.copy()
        midline = float(out[0, 0])
        half_px = min(midline - bounds[0], bounds[1] - midline)
        if half_px <= 0:
            self.last_scale = 0.0
            return out

        dens = _kde_1d_density(out[:, 1], bw_adjust=self.bw_adjust)
        u = 2.0 * _van_der_corput(out.shape[0]) - 1.0
        out[:, 0] = midline + u * (half_px * dens)
        self.last_scale = 1.0
        return out

    def __call__(self, points, center):
        """Swarm ``points``, a PathCollection, around the ``center`` position."""
        ax = points.axes
        dpi = ax.figure.dpi

        orig_xy_data = points.get_offsets()
        if orig_xy_data.shape[0] == 0:
            return

        # Reset the categorical positions to the center line
        cat_idx = 1 if self.orient == "y" else 0
        orig_xy_data[:, cat_idx] = center

        # Transform data coordinates to plain float64 display (pixel) coordinates once
        # (points.get_offsets() returns a MaskedArray, which is much slower to index).
        orig_x_data, orig_y_data = orig_xy_data.T
        orig_xy = np.asarray(ax.transData.transform(orig_xy_data), dtype=float)

        # Order variables so column 0 is always the categorical axis
        if self.orient == "y":
            orig_xy = orig_xy[:, [1, 0]]

        # Compute each point's radius in display pixels
        sizes = points.get_sizes()
        if sizes.size == 1:
            sizes = np.repeat(sizes, orig_xy.shape[0])
        edge = points.get_linewidth().item()
        radii = (np.sqrt(sizes) + edge) / 2 * (dpi / 72)

        orig_xyr = np.column_stack([orig_xy, radii])

        # Sort once along the value axis
        sorter = np.argsort(orig_xyr[:, 1], kind="mergesort")
        orig_xyr_sorted = orig_xyr[sorter]

        ref_val = orig_xy_data[0, 1 - cat_idx]
        low_px, high_px, t_fwd, t_inv = self._gutter_bounds_px(ax, center, ref_val)

        if self.overflow == "shrink":
            swarmed_sorted = self._shrink_beeswarm(orig_xyr_sorted, low_px, high_px)
        elif self.overflow == "compress":
            swarmed_sorted = self._compress_beeswarm(orig_xyr_sorted, low_px, high_px)
        elif self.overflow == "quasirandom":
            swarmed_sorted = self._quasirandom_beeswarm(orig_xyr_sorted, low_px, high_px)
        else:
            swarmed_sorted = self.beeswarm(orig_xyr_sorted)

        # Restore original point order
        new_xyr = np.empty_like(swarmed_sorted)
        new_xyr[sorter] = swarmed_sorted

        # Transform final coordinates back to data space once
        if self.orient == "y":
            new_xy = new_xyr[:, [1, 0]]
        else:
            new_xy = new_xyr[:, :2]
        new_x_data, new_y_data = ax.transData.inverted().transform(new_xy).T

        cat_coords = new_y_data if self.orient == "y" else new_x_data

        if self.overflow == "random":
            self.add_randomly(cat_coords, center, t_fwd, t_inv)
            self.gutters = False
        elif self.overflow == "gutters":
            self.add_gutters(cat_coords, center, t_fwd, t_inv)
        else:
            # Clamp any residual floating-point epsilon silently without warning spam
            half_width = self.width / 2
            low_gutter = t_inv(t_fwd(center) - half_width)
            high_gutter = t_inv(t_fwd(center) + half_width)
            lo_b, hi_b = (
                (low_gutter, high_gutter)
                if low_gutter <= high_gutter
                else (high_gutter, low_gutter)
            )
            np.clip(cat_coords, lo_b, hi_b, out=cat_coords)
            self.gutters = False

        if self.orient == "y":
            points.set_offsets(np.c_[orig_x_data, new_y_data])
        else:
            points.set_offsets(np.c_[new_x_data, orig_y_data])

    def add_gutters(self, points, center, trans_fwd, trans_inv):
        """Stop points from extending beyond their territory."""
        half_width = self.width / 2
        low_gutter = trans_inv(trans_fwd(center) - half_width)
        high_gutter = trans_inv(trans_fwd(center) + half_width)
        if low_gutter > high_gutter:
            low_gutter, high_gutter = high_gutter, low_gutter

        off_low = points < low_gutter
        if off_low.any():
            points[off_low] = low_gutter
        off_high = points > high_gutter
        if off_high.any():
            points[off_high] = high_gutter

        gutter_prop = (off_high | off_low).sum() / len(points)
        if gutter_prop > self.warn_thresh:
            msg = (
                "{:.1%} of the points cannot be placed as swarm; you may want to decrease"
                " the size of the markers, use stripplot, or set overflow='shrink'."
            ).format(gutter_prop)
            warnings.warn(msg, UserWarning)

        self.gutters = bool(gutter_prop > 0)
        return points

    def add_randomly(self, points, center, trans_fwd, trans_inv):
        """Randomly place overflowing points within the strip bounds."""
        half_width = self.width / 2
        low_bound = trans_inv(trans_fwd(center) - half_width)
        high_bound = trans_inv(trans_fwd(center) + half_width)
        if low_bound > high_bound:
            low_bound, high_bound = high_bound, low_bound

        off_low = points < low_bound
        off_high = points > high_bound

        if off_low.any():
            points[off_low] = self._rng.uniform(low_bound, high_bound, size=off_low.sum())
        if off_high.any():
            points[off_high] = self._rng.uniform(low_bound, high_bound, size=off_high.sum())

        gutter_prop = (off_high | off_low).sum() / len(points)
        if gutter_prop > self.warn_thresh:
            msg = (
                "{:.1%} of the points cannot be placed as swarm; you may want to decrease"
                " the size of the markers, use stripplot, or set overflow='shrink'."
            ).format(gutter_prop)
            warnings.warn(msg, UserWarning)

        return points


class _CategoricalPlotter(_ORIG_CATEGORICAL_PLOTTER):
    """Thin wrapper around seaborn's ``_CategoricalPlotter`` forwarding swarm options."""

    _is_betterbeeswarm = True
    _orig_categorical_plotter = _ORIG_CATEGORICAL_PLOTTER

    @wraps(_ORIG_PLOT_SWARMS)
    def plot_swarms(self, dodge, color, warn_thresh, plot_kws):
        plot_kws = dict(plot_kws)
        cfg = _pop_swarm_config(plot_kws, fallback=_SWARM_CONFIG.get())

        token = _SWARM_CONFIG.set(cfg)
        try:
            return super().plot_swarms(
                dodge=dodge,
                color=color,
                warn_thresh=warn_thresh,
                plot_kws=plot_kws,
            )
        finally:
            _SWARM_CONFIG.reset(token)


@wraps(_ORIG_SWARMPLOT)
def swarmplot(*args, **kwargs):
    cfg = _pop_swarm_config(kwargs)

    token = _SWARM_CONFIG.set(cfg)
    try:
        return _ORIG_SWARMPLOT(*args, **kwargs)
    finally:
        _SWARM_CONFIG.reset(token)


swarmplot._is_betterbeeswarm = True
swarmplot._orig_swarmplot = _ORIG_SWARMPLOT


def install():
    """Patch seaborn to use BetterBeeswarm's Beeswarm, plotter, and swarmplot."""
    _sns_cat.Beeswarm = Beeswarm
    _sns_cat._CategoricalPlotter = _CategoricalPlotter
    _sns_cat.swarmplot = swarmplot
    sns.swarmplot = swarmplot


def uninstall():
    """Restore seaborn's original Beeswarm, plotter, and swarmplot."""
    _sns_cat.Beeswarm = _ORIG_BEESWARM
    _sns_cat._CategoricalPlotter = _ORIG_CATEGORICAL_PLOTTER
    _sns_cat.swarmplot = _ORIG_SWARMPLOT
    sns.swarmplot = _ORIG_SWARMPLOT


install()
