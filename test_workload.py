import unittest
from copy import deepcopy
from logic import (compute_member_workloads, calculate_fairness_index,
                   suggest_redistribution, execute_auto_balance, choose_best_pic)


def member(name, capacity):
    return {'id': name, 'name': name, 'weekly_capacity': capacity}


def task(id_, pic, hours, difficulty='Easy', status='To Do'):
    return {'id': id_, 'title': id_, 'pic': pic, 'hours': hours,
            'difficulty': difficulty, 'status': status}


class TestWorkload(unittest.TestCase):
    def test_hard_task_capacity(self):
        data = {'members': [member('A', 10)], 'tasks': [task('1', 'A', 6, 'Hard')]}
        m = compute_member_workloads(data)['members'][0]
        self.assertEqual(m['capacity_pct'], 60)
        self.assertEqual(m['active_score'], 12)
        self.assertFalse(m['is_over_capacity'])
        self.assertEqual(m['remaining_capacity'], 4)

    def test_completed_history(self):
        data = {'members': [member('A', 10)], 'tasks': [task('1', 'A', 6, 'Hard', 'Done')]}
        m = compute_member_workloads(data)['members'][0]
        self.assertEqual(m['active_hours'], 0)
        self.assertEqual(m['capacity_pct'], 0)
        self.assertEqual(m['completed_score'], 12)
        self.assertEqual(m['total_score'], 12)

    def test_over_capacity(self):
        data = {'members': [member('A', 10)], 'tasks': [task('1', 'A', 12)]}
        m = compute_member_workloads(data)['members'][0]
        self.assertEqual(m['excess_hours'], 2)
        self.assertTrue(m['is_over_capacity'])

    def test_proportional_workload(self):
        data = {'members': [member('A', 10), member('B', 20)],
                'tasks': [task('1', 'A', 5), task('2', 'B', 10)]}
        self.assertEqual(calculate_fairness_index(data), 100)
        self.assertTrue(all(m['status'] == 'Seimbang' for m in compute_member_workloads(data)['members']))

    def test_empty_team(self):
        self.assertEqual(compute_member_workloads({})['members'], [])

    def test_no_tasks(self):
        self.assertEqual(compute_member_workloads({'members': [member('A', 10)]})['members'][0]['status'], 'Seimbang')


class TestAutoBalance(unittest.TestCase):
    def setUp(self):
        self.data = {'members': [member('A', 10), member('B', 5), member('C', 15)],
                     'tasks': [task('1', 'A', 9, status='In Progress'), task('2', 'A', 3),
                               task('3', 'B', 4), task('4', 'C', 7)]}

    def test_safe_recipient(self):
        rec = suggest_redistribution(self.data)
        self.assertEqual(rec['task_id'], '2')
        self.assertEqual(rec['to_member'], 'C')
        self.assertLessEqual(rec['to_cap_after'], 100)
        self.assertGreaterEqual(rec['fairness_after'], rec['fairness_before'])

    def test_preview_no_mutation(self):
        old = deepcopy(self.data)
        suggest_redistribution(self.data)
        self.assertEqual(self.data, old)

    def test_execute(self):
        rec = execute_auto_balance(self.data, 1)[0]
        self.assertEqual(self.data['tasks'][1]['pic'], rec['to_member'])
        self.assertEqual(calculate_fairness_index(self.data), rec['fairness_after'])

    def test_no_safe_receiver(self):
        self.data['members'][2]['weekly_capacity'] = 7
        self.assertIsNone(suggest_redistribution(self.data))

    def test_protect_in_progress_and_done(self):
        self.data['tasks'][1]['status'] = 'Done'
        self.assertIsNone(suggest_redistribution(self.data))

    def test_balanced_no_move(self):
        data = {'members': [member('A', 10), member('B', 10)],
                'tasks': [task('1', 'A', 5), task('2', 'B', 5)]}
        self.assertEqual(execute_auto_balance(data, 5), [])

    def test_multiple_moves_monotonic(self):
        for rec in execute_auto_balance(self.data, 5):
            self.assertGreaterEqual(rec['fairness_after'], rec['fairness_before'])
            self.assertLessEqual(rec['to_cap_after'], 100)

    def test_choose_best_pic_picks_lightest_safe_member(self):
        self.assertEqual(choose_best_pic(self.data, 2, 'Medium'), 'C')
        # If C has no capacity left, picks B (fits capacity) over overloaded A
        self.data['members'][2]['weekly_capacity'] = 6
        self.assertEqual(choose_best_pic(self.data, 2, 'Medium'), 'B')


if __name__ == '__main__':
    unittest.main()
