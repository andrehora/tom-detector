import unittest

from tom_detector.__main__ import RUNNER, LinesOnlySpotFlow, with_defaults


class TestDefaults(unittest.TestCase):

    def test_report_name_defaults_to_target(self):
        self.assertEqual(with_defaults(['-t', 'calendar', 'test.test_calendar']),
                         ['-s', RUNNER, '-arg', 'calendar', '-t', 'calendar', 'test.test_calendar'])

    def test_report_name_is_first_target(self):
        self.assertEqual(with_defaults(['-t', 'email', '-t', 'json', 'tests'])[:4],
                         ['-s', RUNNER, '-arg', 'email'])

    def test_given_report_name_is_kept(self):
        args = ['-t', 'calendar', '-arg', 'cal', 'test.test_calendar']
        self.assertEqual(with_defaults(args), ['-s', RUNNER] + args)

    def test_no_target_no_report_name(self):
        args = ['-f', 'app.py', 'tests']
        self.assertEqual(with_defaults(args), ['-s', RUNNER] + args)

    def test_given_script_is_left_alone(self):
        args = ['-t', 'calendar', '-s', 'other.py', 'test.test_calendar']
        self.assertEqual(with_defaults(args), args)

    def test_options_of_the_test_command_are_ignored(self):
        # pytest's own -s must not count as tom_detector's script
        args = ['-t', 'app', 'pytest', 'tests', '-s']
        self.assertEqual(with_defaults(args), ['-s', RUNNER, '-arg', 'app'] + args)


class TestLinesOnly(unittest.TestCase):

    def test_no_states_are_collected(self):
        collector = LinesOnlySpotFlow().collector
        self.assertFalse(collector.collect_arg_states)
        self.assertFalse(collector.collect_return_states)
        self.assertFalse(collector.collect_yield_states)
        self.assertFalse(collector.collect_exception_states)


if __name__ == '__main__':
    unittest.main()
