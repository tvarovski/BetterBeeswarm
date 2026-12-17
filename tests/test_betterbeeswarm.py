import io
from contextlib import redirect_stdout
import unittest
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

import betterbeeswarm
from betterbeeswarm.betterbeeswarm import Beeswarm


class BetterBeeswarmTests(unittest.TestCase):
    def tearDown(self):
        betterbeeswarm.install()
        plt.close("all")

    def test_import_monkeypatches_seaborn(self):
        self.assertIs(sns.categorical.Beeswarm, betterbeeswarm.Beeswarm)
        self.assertIs(sns.categorical._CategoricalPlotter, betterbeeswarm._CategoricalPlotter)
        self.assertIs(sns.categorical.swarmplot, betterbeeswarm.swarmplot)
        self.assertIs(sns.swarmplot, betterbeeswarm.swarmplot)

    def test_install_uninstall_roundtrip(self):
        betterbeeswarm.uninstall()
        self.assertIsNot(sns.swarmplot, betterbeeswarm.swarmplot)
        self.assertIsNot(sns.categorical.Beeswarm, betterbeeswarm.Beeswarm)

        betterbeeswarm.install()
        self.assertIs(sns.swarmplot, betterbeeswarm.swarmplot)
        self.assertIs(sns.categorical.Beeswarm, betterbeeswarm.Beeswarm)

    def test_invalid_overflow_value_raises(self):
        with self.assertRaises(ValueError):
            Beeswarm(overflow="bad-value")
        with self.assertRaises(ValueError):
            sns.swarmplot(data={"g": ["a", "a"], "v": [1, 2]}, x="g", y="v", overflow="bad-value")

    def test_add_gutters_clamps_points(self):
        beeswarm = Beeswarm(overflow="gutters", width=0.8)
        points = np.array([-1.0, 0.0, 1.0])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            beeswarm.add_gutters(points, center=0.0, trans_fwd=lambda x: x, trans_inv=lambda x: x)
        self.assertTrue(np.all(points >= -0.4))
        self.assertTrue(np.all(points <= 0.4))
        self.assertTrue(beeswarm.gutters)

    def test_random_mode_is_reproducible_with_seed(self):
        p1 = np.array([-1.0, 0.0, 1.0])
        p2 = np.array([-1.0, 0.0, 1.0])

        b1 = Beeswarm(overflow="random", width=0.8, random_state=42)
        b2 = Beeswarm(overflow="random", width=0.8, random_state=42)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            b1.add_randomly(p1, center=0.0, trans_fwd=lambda x: x, trans_inv=lambda x: x)
            b2.add_randomly(p2, center=0.0, trans_fwd=lambda x: x, trans_inv=lambda x: x)

        self.assertTrue(np.allclose(p1, p2))

    def test_swarmplot_accepts_random_state_kwarg(self):
        data = {
            "group": ["a"] * 20,
            "value": np.linspace(0, 1, 20),
        }
        ax = sns.swarmplot(data=data, x="group", y="value", overflow="random", random_state=7)
        self.assertGreater(len(ax.collections), 0)

    def test_interval_beeswarm_has_no_overlaps_variable_radii(self):
        rng = np.random.default_rng(123)
        n = 120
        y = np.sort(rng.normal(100.0, 12.0, size=n))
        r = rng.uniform(2.5, 5.5, size=n)
        xyr = np.column_stack([np.full(n, 50.0), y, r])

        placed = Beeswarm().beeswarm(xyr)
        dx = placed[:, 0:1] - placed[:, 0:1].T
        dy = placed[:, 1:2] - placed[:, 1:2].T
        dist = np.hypot(dx, dy)
        req = r[:, None] + r[None, :]
        np.fill_diagonal(dist, np.inf)
        self.assertTrue(np.all(dist >= req - 1e-9))

    def test_shrink_resolves_dense_overflow_quietly_and_in_bounds(self):
        rng = np.random.default_rng(0)
        data = {
            "group": ["dense"] * 250 + ["sparse"] * 5,
            "value": np.concatenate([rng.normal(0, 0.3, 250), np.linspace(-1, 1, 5)]),
        }
        fig, ax = plt.subplots(figsize=(4, 4))
        buf = io.StringIO()
        with warnings.catch_warnings(record=True) as caught, redirect_stdout(buf):
            warnings.simplefilter("always")
            sns.swarmplot(data=data, x="group", y="value", size=6, overflow="shrink", ax=ax)
            fig.canvas.draw()

        self.assertEqual(buf.getvalue(), "")
        user_warnings = [w for w in caught if issubclass(w.category, UserWarning)]
        self.assertEqual(len(user_warnings), 0)

        dense_offsets = ax.collections[0].get_offsets()
        self.assertEqual(dense_offsets.shape[0], 250)
        self.assertTrue(np.all(dense_offsets[:, 0] >= -0.4 - 1e-6))
        self.assertTrue(np.all(dense_offsets[:, 0] <= 0.4 + 1e-6))

    def test_shrink_terminates_on_identical_values(self):
        data = {"group": ["ties"] * 200, "value": np.ones(200)}
        fig, ax = plt.subplots(figsize=(3, 3))
        sns.swarmplot(data=data, x="group", y="value", size=6, overflow="shrink", ax=ax)
        fig.canvas.draw()
        offsets = ax.collections[0].get_offsets()
        self.assertTrue(np.all(offsets[:, 0] >= -0.4 - 1e-6))
        self.assertTrue(np.all(offsets[:, 0] <= 0.4 + 1e-6))

    def test_horizontal_orient_y_shrink(self):
        rng = np.random.default_rng(1)
        data = {"group": ["a"] * 120, "value": rng.normal(0, 0.5, 120)}
        fig, ax = plt.subplots(figsize=(4, 3))
        sns.swarmplot(data=data, x="value", y="group", size=6, overflow="shrink", ax=ax)
        fig.canvas.draw()
        offsets = ax.collections[0].get_offsets()
        self.assertTrue(np.all(offsets[:, 1] >= -0.4 - 1e-6))
        self.assertTrue(np.all(offsets[:, 1] <= 0.4 + 1e-6))

    def test_catplot_kind_swarm_supports_overflow_and_random_state(self):
        rng = np.random.default_rng(2)
        data = {
            "group": ["a"] * 80 + ["b"] * 80,
            "facet": (["f1"] * 40 + ["f2"] * 40) * 2,
            "value": rng.normal(0, 0.5, 160),
        }
        g = sns.catplot(
            data=data,
            kind="swarm",
            x="group",
            y="value",
            col="facet",
            size=6,
            overflow="shrink",
            height=2.5,
        )
        g.figure.canvas.draw()
        for ax in g.axes.flat:
            for col in ax.collections:
                offsets = col.get_offsets()
                # centers are 0 and 1, width=0.8 -> within 0.4 of nearest integer center
                centers = np.round(offsets[:, 0])
                self.assertTrue(np.all(np.abs(offsets[:, 0] - centers) <= 0.4 + 1e-6))

    def test_compress_and_quasirandom_stay_in_bounds_quietly(self):
        rng = np.random.default_rng(10)
        data = {
            "group": ["dense"] * 400 + ["sparse"] * 8,
            "value": np.concatenate([rng.normal(0, 0.4, 400), np.linspace(-2, 2, 8)]),
        }
        for mode in ("compress", "quasirandom"):
            with self.subTest(mode=mode):
                fig, ax = plt.subplots(figsize=(4, 4))
                buf = io.StringIO()
                with warnings.catch_warnings(record=True) as caught, redirect_stdout(buf):
                    warnings.simplefilter("always")
                    sns.swarmplot(data=data, x="group", y="value", size=6, overflow=mode, ax=ax)
                    fig.canvas.draw()

                self.assertEqual(buf.getvalue(), "")
                user_warnings = [w for w in caught if issubclass(w.category, UserWarning)]
                self.assertEqual(len(user_warnings), 0)

                dense_offsets = ax.collections[0].get_offsets()
                self.assertTrue(np.all(dense_offsets[:, 0] >= -0.4 - 1e-6))
                self.assertTrue(np.all(dense_offsets[:, 0] <= 0.4 + 1e-6))
                # Points should actually spread horizontally rather than collapsing to center
                self.assertGreater(np.ptp(dense_offsets[:, 0]), 0.5)
                plt.close(fig)

    def test_quasirandom_is_deterministic_and_handles_identical_values(self):
        data_ties = {"group": ["ties"] * 200, "value": np.ones(200)}
        offsets_runs = []
        for _ in range(2):
            fig, ax = plt.subplots(figsize=(3, 3))
            sns.swarmplot(data=data_ties, x="group", y="value", size=6, overflow="quasirandom", ax=ax)
            fig.canvas.draw()
            offsets_runs.append(np.asarray(ax.collections[0].get_offsets(), dtype=float))
            plt.close(fig)

        self.assertTrue(np.allclose(offsets_runs[0], offsets_runs[1]))
        self.assertTrue(np.all(offsets_runs[0][:, 0] >= -0.4 - 1e-6))
        self.assertTrue(np.all(offsets_runs[0][:, 0] <= 0.4 + 1e-6))

    def test_sparse_group_untouched_across_all_overflow_modes(self):
        data = {"group": ["sparse"] * 6, "value": np.linspace(0, 10, 6)}
        results = {}
        for mode in ("gutters", "shrink", "random", "compress", "quasirandom"):
            fig, ax = plt.subplots(figsize=(3, 3))
            sns.swarmplot(data=data, x="group", y="value", size=5, overflow=mode, ax=ax)
            fig.canvas.draw()
            results[mode] = np.asarray(ax.collections[0].get_offsets(), dtype=float)
            plt.close(fig)

        base = results["gutters"]
        for mode, arr in results.items():
            with self.subTest(mode=mode):
                self.assertTrue(np.allclose(arr, base))

    def test_horizontal_orient_y_compress_and_quasirandom(self):
        rng = np.random.default_rng(11)
        data = {"group": ["a"] * 180, "value": rng.normal(0, 0.5, 180)}
        for mode in ("compress", "quasirandom"):
            with self.subTest(mode=mode):
                fig, ax = plt.subplots(figsize=(4, 3))
                sns.swarmplot(data=data, x="value", y="group", size=6, overflow=mode, ax=ax)
                fig.canvas.draw()
                offsets = ax.collections[0].get_offsets()
                self.assertTrue(np.all(offsets[:, 1] >= -0.4 - 1e-6))
                self.assertTrue(np.all(offsets[:, 1] <= 0.4 + 1e-6))
                plt.close(fig)

    def test_bw_adjust_controls_quasirandom_smoothing_and_validates(self):
        with self.assertRaises(ValueError):
            Beeswarm(overflow="quasirandom", bw_adjust=0)
        with self.assertRaises(ValueError):
            Beeswarm(overflow="quasirandom", bw_adjust=-0.5)
        with self.assertRaises(ValueError):
            Beeswarm(overflow="quasirandom", bw_adjust=True)
        with self.assertRaises(ValueError):
            sns.swarmplot(
                data={"g": ["a", "a"], "v": [1, 2]},
                x="g",
                y="v",
                overflow="quasirandom",
                bw_adjust=float("nan"),
            )

        # Bimodal distribution: smaller bw_adjust should yield a narrower waist between modes
        rng = np.random.default_rng(99)
        y = np.concatenate([rng.normal(20, 3, 250), rng.normal(60, 3, 250)])
        data = {"group": ["b"] * 500, "value": y}
        waist_widths = {}
        for bw in (0.4, 2.0):
            fig, ax = plt.subplots(figsize=(4, 4))
            sns.swarmplot(
                data=data,
                x="group",
                y="value",
                size=5,
                overflow="quasirandom",
                bw_adjust=bw,
                ax=ax,
            )
            fig.canvas.draw()
            offsets = np.asarray(ax.collections[0].get_offsets(), dtype=float)
            # Check points near the gap/shoulders (between 28 and 52)
            mid_mask = (offsets[:, 1] > 28) & (offsets[:, 1] < 52)
            waist_widths[bw] = float(np.max(np.abs(offsets[mid_mask, 0])))
            plt.close(fig)

        self.assertLess(waist_widths[0.4], waist_widths[2.0])

        # Also works through catplot
        g = sns.catplot(
            data=data,
            kind="swarm",
            x="group",
            y="value",
            size=5,
            overflow="quasirandom",
            bw_adjust=0.5,
            height=2.5,
        )
        g.figure.canvas.draw()
        offsets = np.asarray(g.axes.flat[0].collections[0].get_offsets(), dtype=float)
        self.assertTrue(np.all(np.abs(offsets[:, 0]) <= 0.4 + 1e-6))


if __name__ == "__main__":
    unittest.main()
