"""Geometry and CLI regression tests; run with unittest discover -s tests -v."""

import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace

os.environ['MPLBACKEND'] = 'Agg'

import matplotlib

matplotlib.use('Agg', force=True)
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

import mo_phong_do_xe_hai_cung_tron as simulation


class GeometryTests(unittest.TestCase):
    def test_default_geometry_against_independent_values(self):
        g = simulation.calculate_geometry(simulation.Parameters())
        expected = {
            'D': 13.5, 'alpha': math.asin(13 / 16),
            'beta': math.acos(13 / 16), 'Pf_min': math.sqrt(1152),
            'N': 6 * math.sqrt(87), 'M': 6 * math.sqrt(87) + 2,
            'E': 48 * math.acos(13 / 16),
            'F': 48 * math.acos(13 / 16), 'H': 18,
            'total': 96 * math.acos(13 / 16) + 2, 'Ds1_min': 18,
        }
        self.assertEqual(set(g), set(expected))
        for key, value in expected.items():
            with self.subTest(key=key):
                self.assertAlmostEqual(g[key], value)

    def test_geometry_relations_for_different_parameters(self):
        for p in (simulation.Parameters(Wc=4, R=12, Ds=0, Pd=0),
                  simulation.Parameters(Wc=10, R=30, Ds=50, Pd=7),
                  simulation.Parameters(Wc=9, R=48, Ds=183, Pd=0)):
            with self.subTest(parameters=p):
                g = simulation.calculate_geometry(p)
                self.assertAlmostEqual(g['H'], p.Ds + p.Wc)
                self.assertAlmostEqual(g['Pf_min'] ** 2, 8 * p.R * p.Wc / 3)
                self.assertAlmostEqual(g['M'] - g['N'], p.Pd)
                self.assertAlmostEqual(g['E'], g['F'])
                self.assertAlmostEqual(g['total'], 2 * p.R * g['beta'] + p.Pd)
                np.testing.assert_allclose(
                    simulation.pose_at_distance(g['total'], p, g),
                    (g['M'], 0, 0), atol=1e-12)

    def test_invalid_dimensions_and_speed(self):
        for name in ('Wc', 'Lc', 'R', 'speed'):
            for value in (0, -1):
                with self.subTest(name=name, value=value):
                    with self.assertRaises(ValueError):
                        simulation.calculate_geometry(
                            replace(simulation.Parameters(), **{name: value}))

    def test_negative_distances(self):
        for name in ('Ds', 'Pd'):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    simulation.calculate_geometry(
                        replace(simulation.Parameters(), **{name: -1}))

    def test_unreachable_lateral_offset(self):
        with self.assertRaisesRegex(ValueError, 'alpha'):
            simulation.calculate_geometry(simulation.Parameters(Ds=184))

    def test_speed_fps_and_car_length_do_not_change_geometry(self):
        p = simulation.Parameters()
        self.assertEqual(simulation.calculate_geometry(p),
                         simulation.calculate_geometry(replace(p, speed=50, fps=60, Lc=40)))


class TrajectoryTests(unittest.TestCase):
    def setUp(self):
        self.p = simulation.Parameters()
        self.g = simulation.calculate_geometry(self.p)

    def pose(self, distance):
        return simulation.pose_at_distance(distance, self.p, self.g)

    def test_start_join_end_and_straight_midpoint(self):
        g, p = self.g, self.p
        cases = (
            (0, (0, g['H'], 0)),
            (g['E'], (g['N'] / 2, g['H'] / 2, -g['beta'])),
            (g['E'] + g['F'], (g['N'], 0, 0)),
            (g['E'] + g['F'] + p.Pd / 2, (g['N'] + p.Pd / 2, 0, 0)),
            (g['total'], (g['M'], 0, 0)),
        )
        for distance, expected in cases:
            with self.subTest(distance=distance):
                np.testing.assert_allclose(self.pose(distance), expected, atol=1e-12)

    def test_distance_is_clamped_to_path(self):
        np.testing.assert_allclose(self.pose(-100), self.pose(0))
        np.testing.assert_allclose(self.pose(self.g['total'] + 100),
                                   self.pose(self.g['total']))

    def test_pose_is_continuous_at_both_joins(self):
        for distance in (self.g['E'], self.g['E'] + self.g['F']):
            with self.subTest(distance=distance):
                np.testing.assert_allclose(self.pose(distance - 1e-7),
                                           self.pose(distance + 1e-7), atol=3e-7, rtol=0)

    def test_tangent_matches_heading_on_arcs_and_straight(self):
        for distance in (self.g['E'] / 2, self.g['E'] + self.g['F'] / 2,
                         self.g['E'] + self.g['F'] + self.p.Pd / 2):
            with self.subTest(distance=distance):
                epsilon = 1e-5
                tangent = (np.array(self.pose(distance + epsilon)[:2]) -
                           np.array(self.pose(distance - epsilon)[:2])) / (2 * epsilon)
                heading = self.pose(distance)[2]
                np.testing.assert_allclose(tangent, (math.cos(heading), math.sin(heading)),
                                           atol=1e-8, rtol=0)

    def test_each_arc_has_expected_radius(self):
        p, g = self.p, self.g
        for start, center in ((0, (0, g['H'] - p.R)),
                              (g['E'], (g['N'], p.R))):
            for fraction in (0.1, 0.5, 0.9):
                with self.subTest(start=start, fraction=fraction):
                    x, y, _ = self.pose(start + fraction * g['E'])
                    self.assertAlmostEqual(math.hypot(x - center[0], y - center[1]), p.R)

    def test_zero_straight_distance_finishes_at_second_arc_end(self):
        p = replace(self.p, Pd=0)
        g = simulation.calculate_geometry(p)
        np.testing.assert_allclose(simulation.pose_at_distance(g['total'], p, g),
                                   (g['N'], 0, 0), atol=1e-12)


class CarAndPlotTests(unittest.TestCase):
    def test_axis_aligned_corner_order(self):
        corners = simulation.car_corners(3, 4, 0, simulation.Parameters())
        np.testing.assert_allclose(corners, ((13, 8.5), (13, -0.5),
                                             (-7, -0.5), (-7, 8.5)))

    def test_rotation_preserves_center_dimensions_and_right_angles(self):
        p = simulation.Parameters()
        for theta in (math.pi / 2, -math.pi / 3, math.pi):
            with self.subTest(theta=theta):
                corners = simulation.car_corners(5, -3, theta, p)
                np.testing.assert_allclose(corners.mean(axis=0), (5, -3), atol=1e-12)
                edges = np.roll(corners, -1, axis=0) - corners
                np.testing.assert_allclose(np.linalg.norm(edges, axis=1),
                                           (p.Wc, p.Lc, p.Wc, p.Lc))
                self.assertAlmostEqual(float(np.dot(edges[0], edges[1])), 0)

    def test_plot_contains_complete_trajectory_and_initial_car(self):
        p = simulation.Parameters()
        g = simulation.calculate_geometry(p)
        fig, ax, car, head, visited, status, distances, positions = simulation.setup_plot(p, g)
        self.addCleanup(plt.close, fig)
        self.assertIs(car.axes, ax)
        self.assertIs(status.axes, ax)
        self.assertEqual(positions.shape, (len(distances), 2))
        self.assertTrue(np.all(np.diff(distances) > 0))
        np.testing.assert_allclose(positions[[0, -1]], ((0, g['H']), (g['M'], 0)), atol=1e-12)
        np.testing.assert_allclose(car.get_xy()[:4],
                                   simulation.car_corners(0, g['H'], 0, p))
        fig.canvas.draw()


class ReversePlaybackTests(unittest.TestCase):
    def setUp(self):
        self.p = simulation.Parameters()
        self.g = simulation.calculate_geometry(self.p)

    def test_reverse_velocity_points_away_from_front(self):
        for distance in (self.g['E']/2, self.g['E']+self.g['F']/2,
                         self.g['total']-1):
            with self.subTest(distance=distance):
                before = simulation.reverse_pose_at_distance(distance-1e-5, self.p, self.g)
                after = simulation.reverse_pose_at_distance(distance+1e-5, self.p, self.g)
                _, _, heading = simulation.reverse_pose_at_distance(distance, self.p, self.g)
                velocity = (np.array(after[:2])-before[:2]) / 2e-5
                self.assertAlmostEqual(float(velocity @ np.array(
                    [math.cos(heading), math.sin(heading)])), -1, places=7)

    def test_controls_seek_pause_finish_and_restart(self):
        view = simulation.ParkingSimulation(self.p, self.g)
        self.addCleanup(plt.close, view.fig)
        view.add_controls()
        view.seek(view.frame_count//2)
        self.assertTrue(view.paused)
        current = view.frame
        view.tick(None)
        self.assertEqual(view.frame, current)
        view.toggle_pause()
        view.tick(None)
        self.assertEqual(view.frame, current+1)
        view.seek(view.frame_count-2)
        view.toggle_pause()
        view.tick(None)
        self.assertTrue(view.paused)
        self.assertIn('DA DO XE XONG', view.status.get_text())
        self.assertFalse(view.motion.get_visible())
        np.testing.assert_allclose(view.car.get_xy()[:4].mean(axis=0),
                                   (self.g['M'], 0), atol=1e-12)
        view.restart()
        self.assertEqual(view.frame, 0)
        self.assertFalse(view.paused)
        self.assertTrue(view.motion.get_visible())
        self.assertEqual(view.slider.val, 0)


class CommandLineTests(unittest.TestCase):
    script = Path(simulation.__file__).resolve()

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(self.script), *args],
                              capture_output=True, text=True, timeout=60,
                              env={**os.environ, 'MPLBACKEND': 'Agg'})

    def test_help(self):
        result = self.run_cli('--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--save-gif', result.stdout)

    def test_no_show_without_export(self):
        result = self.run_cli('--no-show')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Tong quang duong:', result.stdout)

    def test_invalid_fps(self):
        for fps in ('0', '-1', '1.5'):
            with self.subTest(fps=fps):
                result = self.run_cli('--fps', fps, '--no-show')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn('fps', result.stderr)

    def test_nonpositive_speed(self):
        for speed in ('0', '-1'):
            with self.subTest(speed=speed):
                result = self.run_cli('--speed', speed, '--no-show')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('ValueError', result.stderr)

    def test_export_png_and_animated_gif_creates_parent_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            png = Path(directory) / 'nested' / 'trajectory.png'
            gif = Path(directory) / 'nested' / 'trajectory.gif'
            result = self.run_cli('--speed', '10000', '--fps', '1',
                                  '--save-png', str(png), '--save-gif', str(gif), '--no-show')
            self.assertEqual(result.returncode, 0, result.stderr)
            for path, format_name in ((png, 'PNG'), (gif, 'GIF')):
                with self.subTest(format=format_name), Image.open(path) as exported:
                    self.assertEqual(exported.format, format_name)
                    self.assertGreater(exported.width, 0)
                    self.assertGreater(exported.height, 0)
                    if format_name == 'GIF':
                        self.assertEqual(exported.n_frames, 2)
                        exported.seek(1)
                    exported.load()


if __name__ == '__main__':
    unittest.main()
