"""Run SpotFlow with tom_detector's runner.

Takes the same arguments as "python -m spotflow", for example:

    python -m tom_detector -t calendar test.test_calendar

When no -s/--script is given, it uses tom_detector's runner.py, and the report
name (-arg) defaults to the first target (-t).

Only the lines each call runs are needed, so by default SpotFlow collects no
states (arguments, return values, yields, exceptions). A spotflow.cfg in the
working directory still overrides that, as in "python -m spotflow".
"""

import os
import sys
from spotflow import cmdline
from spotflow.api import SpotFlow

RUNNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'runner.py')


class LinesOnlySpotFlow(SpotFlow):
    """SpotFlow that collects only the lines each call runs."""

    def __init__(self):
        super().__init__()
        self.collect_states(arg_states=False, return_states=False,
                            yield_states=False, exception_states=False)


def with_defaults(args):
    """Add "-s runner.py" unless a script is given, and then "-arg <first -t>"
    unless a report name is given.

    SpotFlow's parser decides, so that options of the command to run
    (such as "pytest -s") are not mistaken for tom_detector's own.
    """
    parsed = cmdline.parse_args(args)
    if parsed.script:
        # Another script: its arguments are its own business
        return args
    defaults = ['-s', RUNNER]
    targets = parsed.target_method_full_name or parsed.target_method_short_name
    if not parsed.script_argument and targets:
        defaults += ['-arg', targets[0]]
    return defaults + args


if __name__ == '__main__':
    # SpotFlow's command line creates its SpotFlow object by this name
    cmdline.SpotFlow = LinesOnlySpotFlow
    sys.argv[1:] = with_defaults(sys.argv[1:])

    sys.exit(cmdline.main())
