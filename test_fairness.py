
import unittest
from logic import calculate_fairness_index, get_fairness_status


class TestFairnessIndex(unittest.TestCase):

    def setUp(self):
        self.data = {
            "members": [
                {"name": "A", "weekly_capacity": 10},
                {"name": "B", "weekly_capacity": 10}
            ],
            "tasks": [
                {
                    "pic": "A",
                    "hours": 5,
                    "difficulty": "Easy",
                    "status": "To Do"
                },
                {
                    "pic": "B",
                    "hours": 5,
                    "difficulty": "Easy",
                    "status": "To Do"
                }
            ]
        }

    def test_equal_workload(self):
        self.assertEqual(
            calculate_fairness_index(self.data), 100.0
        )

    def test_unequal_workload(self):
        self.data["tasks"][1]["hours"] = 0

        self.assertEqual(
            calculate_fairness_index(self.data), 50.0
        )

    def test_different_capacity(self):
        self.data["members"][1]["weekly_capacity"] = 20
        self.data["tasks"][1]["hours"] = 10

        self.assertEqual(
            calculate_fairness_index(self.data), 100.0
        )

    def test_no_members(self):
        self.data["members"] = []

        self.assertIsNone(
            calculate_fairness_index(self.data)
        )

    def test_no_tasks(self):
        self.data["tasks"] = []

        self.assertIsNone(
            calculate_fairness_index(self.data)
        )

    def test_completed_tasks(self):
        for task in self.data["tasks"]:
            task["status"] = "Done"

        self.assertIsNone(
            calculate_fairness_index(self.data)
        )

    def test_fairness_status(self):
        self.assertEqual(
            get_fairness_status(100), "Well Balanced"
        )
        self.assertEqual(
            get_fairness_status(80), "Needs Improvement"
        )
        self.assertEqual(
            get_fairness_status(50), "High Imbalance"
        )
        self.assertEqual(
            get_fairness_status(None), "No Active Workload"
        )


if __name__ == "__main__":
    unittest.main()
