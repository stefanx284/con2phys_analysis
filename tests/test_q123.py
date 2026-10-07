"""Numerical checks with known signals, independent of the study's answers."""
from dataclasses import replace
import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from con2phys_q123 import Settings, band_power, excursions, ripple_candidates, compare_areas, summarize_mouse


class EstimatorTests(unittest.TestCase):
    def test_whole_record_rate_keeps_negative_times_and_zero_spike_units(self):
        t = np.arange(10_000) / 500
        units = pd.DataFrame({'cluster_id': [10, 20, 30, 40], 'brain_area': [1, 1, 2, 3]})
        arrays = {'spikes': np.array([-1., 3., 8., 17.]), 'clusters': np.array([10, 10, 30, 40]),
                  **{f'lfp_{a}': np.sin(2 * np.pi * 20 * t)[None, :] for a in (1, 2, 3)}}
        with patch('con2phys_q123.load_mouse', return_value=(units, pd.DataFrame(), arrays)):
            summary, u, *_ = summarize_mouse(1, '.', '.', Settings())
        self.assertEqual(u.set_index('cluster_id').loc[20, 'rate_hz'], 0)
        self.assertAlmostEqual(summary.loc[summary.area == 1, 'rate_hz'].iloc[0], .05)
        self.assertTrue((summary.spikes_outside_zero_based_lfp == 1).all())

    def test_power_units_and_frequency_selection(self):
        cfg = Settings()
        t = np.arange(30 * 500) / 500
        # A sine with amplitude 2 has variance 2; the 150-Hz component is outside Q2.
        signal = 2 * np.sin(2 * np.pi * 20 * t) + 3 * np.sin(2 * np.pi * 150 * t)
        p, _, _, _ = band_power(signal, cfg)
        self.assertAlmostEqual(p, 2.0, places=5)
        p2, _, _, _ = band_power(3 * signal, cfg)
        self.assertAlmostEqual(p2 / p, 9.0, places=5)

    def test_event_boundaries_merging_and_invalid_time(self):
        cfg = Settings()
        z = np.zeros(500)
        z[100:115] = 3; z[106] = 6
        z[120:135] = 3; z[125] = 5
        valid = np.ones(500, dtype=bool)
        events = excursions(z, valid, cfg)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0][:3], (100, 135, 106))
        valid[114:121] = False
        self.assertEqual(excursions(z, valid, cfg), [])

    def test_injected_bursts_and_threshold_nesting(self):
        cfg = Settings()
        rng = np.random.default_rng(2)
        t = np.arange(30 * 500) / 500
        x = rng.normal(0, .1, len(t))
        for center in (5, 12, 20):
            envelope = np.exp(-.5 * ((t - center) / .025) ** 2)
            x += .8 * envelope * np.sin(2 * np.pi * 160 * t)
        info, events, _ = ripple_candidates(x, cfg)
        primary = [e[2] / 500 for e in events if e[3] >= 5]
        for center in (5, 12, 20):
            self.assertTrue(any(abs(peak - center) < .05 for peak in primary))
        self.assertGreaterEqual(info['count_z4'], info['count_z5'])
        self.assertGreaterEqual(info['count_z5'], info['count_z6'])
        flat, _, _ = ripple_candidates(np.zeros(2000), cfg)
        self.assertEqual(flat['status'], 'zero_raw_MAD')
        with self.assertRaises(ValueError):
            ripple_candidates(x, replace(cfg, ripple_high_hz=250))

    def test_paired_bootstrap_and_ties(self):
        frame = pd.DataFrame([{'mouse': m, 'area': a, 'value': m + a}
                              for m in range(1, 9) for a in (1, 2, 3)])
        low = compare_areas(frame, 'value', 'lowest', n_boot=2000)
        high = compare_areas(frame, 'value', 'highest', n_boot=2000)
        self.assertEqual(low['answer'], 'Brain area 1')
        self.assertEqual(high['answer'], 'Brain area 3')
        self.assertTrue(np.allclose(low['pairs'].simultaneous_ci_low, [-1, -2, -1]))
        frame['value'] = 1
        self.assertEqual(compare_areas(frame, 'value', 'lowest', n_boot=2000)['answer'],
                         'Not enough data / no differences')


if __name__ == '__main__':
    unittest.main()
