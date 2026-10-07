"""Second-stage mechanics tested against known signals, not biological labels."""
import unittest
import numpy as np
import pandas as pd
from con2phys_q3_review import features, deduplicate, summarize


class ReviewTests(unittest.TestCase):
    def test_burst_and_impulse(self):
        rng = np.random.default_rng(284)
        t = (np.arange(2000) - 1000) / 500
        x = .02 * rng.normal(size=len(t)) + np.sin(2 * np.pi * 160 * t) * np.exp(-(t / .035)**2)
        f = features(x, 1000)
        self.assertGreater(f['spectral_ratio'], 3)
        self.assertGreater(f['transient_ratio'], 2)
        self.assertGreaterEqual(f['raw_cycles'], 4)
        impulse = np.zeros(2000); impulse[1000] = 10
        self.assertLess(features(impulse, 1000)['raw_cycles'], 4)

    def test_fixed_anchor_and_distinct_channels(self):
        f = pd.DataFrame(dict(peak_s=[1., 1.02, 1.04, 1.08], channel=[0, 0, 1, 2],
                              spectral_ratio=[3., 4., 5., 6.]))
        result = deduplicate(f)
        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0].coincident_channels, 2)
        self.assertEqual(len(deduplicate(f.iloc[:2])), 0)

    def test_missing_context(self):
        with self.assertRaises(ValueError):
            features(np.ones(2000), 20)

    def test_exposure_and_zero_counts(self):
        f = pd.DataFrame(dict(mouse=[1, 1], area=[1, 1], peak_s=[1., 1.02], channel=[0, 1],
                              spectral_ratio=[4., 4.], transient_ratio=[3., 3.], raw_cycles=[5, 5], slow_z=[1., 1.]))
        exposure = pd.DataFrame(dict(mouse=[1, 1, 1], area=[1, 2, 3], valid_s=[120., 120., 30.],
                                     valid_fraction=[.9, .9, .5]))
        s, _ = summarize(f, exposure)
        self.assertEqual(s.iloc[0].rate, .5)
        self.assertEqual(s.iloc[1].rate, 0)
        self.assertTrue(np.isnan(s.iloc[2].rate))
        strict, _ = summarize(f, exposure, slow=True)
        self.assertEqual(strict.iloc[0].rate, 0)


if __name__ == '__main__':
    unittest.main()
