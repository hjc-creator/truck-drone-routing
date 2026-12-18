import unittest
from planner import Planner, deadline, flight_distance, CENTRE, math
import json
from pathlib import Path


class RoutingTests(unittest.TestCase):
    def test_deadlines(self):
        self.assertEqual([deadline(i) for i in (0, 4, 7)], [10800, 7200, 10800])

    def test_airspace(self):
        x, y = CENTRE
        a, b = (x - 1500, y), (x + 1500, y)
        self.assertTrue(math.isinf(flight_distance(a, b, False)))
        self.assertTrue(3000 < flight_distance(a, b) < math.inf)
        self.assertTrue(math.isinf(flight_distance(a, CENTRE)))

    def test_dispatch(self):
        data = Path(__file__).parent / 'data' / 'orders.jsonl'
        orders = map(json.loads, data.read_text().splitlines())
        order = next(o for o in orders if o['case'] == 15000)
        for packs, expected in [(0, 138.329455), (1, 133.594073)]:
            cost, _ = Planner(order, batteries=packs).evaluate((2, 4, 1), True)
            self.assertAlmostEqual(cost, expected, places=4)
