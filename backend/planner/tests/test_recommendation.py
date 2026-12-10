from django.test import SimpleTestCase

from planner.recommendation import recommend, score_route
from planner.risk import RiskLevel


class RecommendationTests(SimpleTestCase):
    def test_fewest_no_travel_miles_wins_even_with_more_severe(self):
        a = score_route(
            "A",
            checkpoint_risks=[RiskLevel.NO_TRAVEL, RiskLevel.LOW],
            segment_miles=[10, 10],
            duration_min=100,
        )
        b = score_route(
            "B",
            checkpoint_risks=[RiskLevel.SEVERE, RiskLevel.SEVERE],
            segment_miles=[10, 10],
            duration_min=500,
        )
        self.assertEqual(recommend([a, b]), "B")

    def test_fewest_severe_miles_wins_when_no_travel_tied(self):
        a = score_route("A", [RiskLevel.SEVERE, RiskLevel.LOW], [25, 25], duration_min=100)
        b = score_route("B", [RiskLevel.HIGH, RiskLevel.HIGH], [25, 25], duration_min=100)
        self.assertEqual(recommend([a, b]), "B")

    def test_fewest_high_miles_tiebreaks_after_severe(self):
        a = score_route("A", [RiskLevel.HIGH, RiskLevel.LOW], [10, 10], duration_min=100)
        b = score_route("B", [RiskLevel.MODERATE, RiskLevel.MODERATE], [10, 10], duration_min=100)
        self.assertEqual(recommend([a, b]), "B")

    def test_avg_risk_tiebreaks_after_high(self):
        a = score_route("A", [RiskLevel.MODERATE, RiskLevel.MODERATE], [10, 10], duration_min=100)
        b = score_route("B", [RiskLevel.LOW, RiskLevel.MODERATE], [10, 10], duration_min=100)
        self.assertEqual(recommend([a, b]), "B")

    def test_shortest_duration_is_final_tiebreak(self):
        a = score_route("A", [RiskLevel.LOW], [10], duration_min=200)
        b = score_route("B", [RiskLevel.LOW], [10], duration_min=100)
        self.assertEqual(recommend([a, b]), "B")

    def test_single_route(self):
        a = score_route("ONLY", [RiskLevel.HIGH], [10], duration_min=100)
        self.assertEqual(recommend([a]), "ONLY")
