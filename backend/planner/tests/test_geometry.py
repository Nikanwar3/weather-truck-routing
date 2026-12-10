from django.test import SimpleTestCase

from planner.geometry import build_checkpoints, haversine_miles, segment_lengths_miles


class HaversineTests(SimpleTestCase):
    def test_zero_distance(self):
        self.assertAlmostEqual(haversine_miles(40.0, -75.0, 40.0, -75.0), 0.0)

    def test_known_distance_roughly_one_degree_latitude(self):
        # ~69 miles per degree of latitude
        dist = haversine_miles(40.0, -75.0, 41.0, -75.0)
        self.assertAlmostEqual(dist, 69.0, delta=1.0)


class SegmentLengthsTests(SimpleTestCase):
    def test_lengths_from_cumulative_miles(self):
        self.assertEqual(segment_lengths_miles([10, 20, 35]), [10, 10, 15])

    def test_single_checkpoint(self):
        self.assertEqual(segment_lengths_miles([42]), [42])


class BuildCheckpointsTests(SimpleTestCase):
    def test_straight_line_checkpoints_every_10_miles(self):
        # A straight line along a latitude from (0,0) to roughly (0, 1deg) ~ 69 miles east.
        coords = [(-75.0, 40.0), (-73.5, 40.0)]
        total_miles = haversine_miles(40.0, -75.0, 40.0, -73.5)
        steps = [{"distance": total_miles * 1609.344, "duration": total_miles * 60}]  # 1 min/mile

        checkpoints = build_checkpoints(coords, steps, interval_miles=10, total_distance_miles=total_miles)

        # Checkpoints at 10, 20, ... up to < total, plus the final destination.
        expected_count = int(total_miles // 10) + 1
        self.assertEqual(len(checkpoints), expected_count)
        self.assertAlmostEqual(checkpoints[-1].mile, total_miles, places=1)
        # ETA roughly matches 1 min/mile assumption.
        self.assertAlmostEqual(checkpoints[0].eta_seconds, 10 * 60, delta=5)

    def test_destination_always_included_as_final_checkpoint(self):
        coords = [(-75.0, 40.0), (-74.9, 40.0)]
        total_miles = haversine_miles(40.0, -75.0, 40.0, -74.9)
        steps = [{"distance": total_miles * 1609.344, "duration": 600}]
        checkpoints = build_checkpoints(coords, steps, interval_miles=50, total_distance_miles=total_miles)
        self.assertEqual(len(checkpoints), 1)
        self.assertAlmostEqual(checkpoints[0].mile, total_miles, places=1)
