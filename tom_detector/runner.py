import ast
import hashlib
import os
import re
from spotflow.info import Analysis, MethodPath
from tom_detector.report import html_report, csv_report


# Methods that are traced but not counted or shown, by name:
# - __getitem__: Python calls it to index, slice and iterate (old-style sequences), so tests that
#   loop over a sequence run several of its paths without testing several behaviors.
# - __subclasshook__: isinstance and issubclass call it for an ABC and, through ABCMeta, for its
#   subclasses (including ones that test helpers create), so its paths are mostly dispatch noise.
IGNORED_METHODS = {'__getitem__', '__subclasshook__'}

# Calls made directly by these callers are traced but not counted or shown:
# - unittest's assertWarns/assertWarnsRegex clears __warningregistry__ in every loaded module,
#   with getattr(module, '__warningregistry__', None). That runs a module-level __getattr__
#   (its "no such attribute" path) without the test asking for it.
IGNORED_CALLERS = {'unittest.case._AssertWarnsContext.__enter__'}

# Reports go to reports/ at the repository root: reports/html/<name>/ and reports/csv/<name>/
REPORTS_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'reports'))


def spotflow_after(monitored_program, *args):

    if not args:
        raise SystemExit('No report name: pass one with -arg <name>, or a target with -t.')
    project_name = args[0]

    assign_tests(monitored_program)
    compute_paths(monitored_program)
    find_test_methods(monitored_program)

    html_dir = os.path.join(REPORTS_DIR, 'html', project_name)
    csv_dir = os.path.join(REPORTS_DIR, 'csv', project_name)

    html_report(monitored_program, html_dir)
    csv_report(monitored_program, csv_dir)

    print_report_paths(html_dir, csv_dir)


def print_report_paths(html_dir, csv_dir):
    print()
    print('Reports:')
    print(f'  HTML: {os.path.join(html_dir, "index.html")}')
    print(f'  CSV:  {os.path.join(csv_dir, "tests.csv")}')


def assign_tests(monitored_program):
    """Set call.test to the test that made the call: the outermost test in its call stack."""
    for call in monitored_program.all_calls():
        call.test = call.tests[0] if call.tests else None


def find_test_methods(monitored_program):

    # The SUT calls made directly by each test, to methods with two or more paths in the whole run.
    # Methods with a single path, ignored methods (IGNORED_METHODS), calls from ignored callers
    # (IGNORED_CALLERS) and indirect calls are ignored: they are not counted in methods, paths
    # or calls.
    app_methods = set(monitored_program.monitored_methods)
    test_calls = {}
    for call in monitored_program.all_calls():
        if (call.test and call.path and call.monitored_method.total_paths >= 2
                and not is_ignored(call.monitored_method)
                and not has_ignored_caller(call)
                and is_direct(call, app_methods)):
            test_calls.setdefault(call.test, []).append(call)

    test_methods = [TestMethod(test_name, test_calls[test_name], test_info)
                    for test_name, test_info in monitored_program.tests.items()
                    if test_name in test_calls]
    # Only the tests without decorators that run 2+ paths of a single counted method: the others
    # are left out of the reports
    test_methods = [test for test in test_methods if is_reported(test)]
    # One report per test definition: a test inherited by several classes is reported once
    test_methods = deduplicate(test_methods)

    monitored_program.tests = test_methods
    monitored_program.test_count = len(test_methods)
    return test_methods


def is_ignored(monitored_method):
    """Whether a method is in IGNORED_METHODS (by its name, in any class)."""
    return monitored_method.full_name.rsplit('.', 1)[-1] in IGNORED_METHODS


def has_ignored_caller(call):
    """Whether the call was made directly by one of IGNORED_CALLERS."""
    stack = call.call_stack
    return len(stack) >= 2 and stack[-2] in IGNORED_CALLERS


def is_direct(call, app_methods):
    """Whether the test made this call itself: no other SUT method between the test and the call.

    Test code (the test's own helpers) and other code (unittest's assertRaises, pytest) may be
    in between. For example, test -> assertRaises -> setfirstweekday is direct, but
    test -> Counter.__init__ -> Counter.update is not: update runs inside another SUT method.
    """
    stack = call.call_stack
    # The last frame of the test in the stack (the stack runs from the outermost frame to the
    # call, whose own entry is its short name)
    test_index = len(stack) - 1 - stack[::-1].index(call.test)
    return not any(frame in app_methods for frame in stack[test_index + 1:-1])


def is_reported(test):
    """A test that calls exactly one counted method and runs two or more of its paths, has no
    decorator, and has more than one line of code (lines_of_code)."""
    return (test.method_count == 1 and test.path_count >= 2
            and not is_decorated(test) and lines_of_code(test.info.code) != 1)


def is_decorated(test):
    """Whether the test function has a decorator (e.g. @support.subTests, @unittest.skipUnless).

    The test's code comes from inspect.getsource, which starts at the first decorator.
    """
    return (test.info.code or '').lstrip().startswith('@')


def lines_of_code(code):
    """Lines of code in the body of a test function: lines of its statements, without the def line,
    decorators, the docstring, blank lines and comment lines. A statement over several lines counts
    each of them. None if the code can't be parsed (the test is then kept).
    """
    func = parse_function(code or '')
    if func is None:
        return None
    body = func.body
    if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)):
        body = body[1:]
    source = code.splitlines()
    numbers = {number for statement in body
               for number in range(statement.lineno, statement.end_lineno + 1)}
    return sum(1 for number in numbers
               if source[number - 1].strip() and not source[number - 1].strip().startswith('#'))


def parse_function(code):
    """The function defined by code (a method's source is indented), with line numbers of code.

    dedent can't remove the indentation when a multi-line string starts at column 0, so indented
    code is parsed as the body of an "if" instead.
    """
    if code[:1].isspace():
        source, offset = 'if 1:\n' + code, 1
    else:
        source, offset = code, 0
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    nodes = tree.body[0].body if offset else tree.body
    if not nodes or not isinstance(nodes[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    if offset:
        ast.increment_lineno(nodes[0], -offset)
    return nodes[0]


def definition_key(test):
    """What identifies the code of a test, the same for every class or fixture that runs it.

    A test method inherited by several TestCase classes (or pytest classes) runs once per class,
    with one id per class (e.g. UstarReadTest.test_x and GzipUstarReadTest.test_x), but it is
    one function: its full name (module and __qualname__, of the class that defines it) and
    source are the same. The source and the full name of a decorated test are those of the
    test itself (inspect.getsource unwraps it, functools.wraps copies __qualname__), not of
    the decorator's wrapper, which many tests share. A pytest parameter suffix ("[...]") is
    kept: each parametrized case is a test of its own.
    """
    name = test.name
    params = name[name.index('['):] if '[' in name else ''
    return test.info.full_name, test.info.code, params


def deduplicate(tests):
    """One test per definition (definition_key), in the order of the first test of each.

    The test kept is the one run by the class that defines the test, if it was reported, or
    else the first. test.copies holds the ids of the others.
    """
    groups = {}
    for test in tests:
        groups.setdefault(definition_key(test), []).append(test)

    kept = []
    for group in groups.values():
        defining = [test for test in group if is_defining_run(test)]
        test = defining[0] if defining else group[0]
        test.copies = [other.name for other in group if other is not test]
        kept.append(test)
    return kept


def is_defining_run(test):
    """Whether the test id is the one of the class (or module) that defines the test function.

    Both unittest and pytest ids are <module>.<class>.<name> (pytest adds "[params]"), and the
    full name is <module>.<qualname> of the function, so they match only for the defining class.
    """
    return test.name.split('[', 1)[0] == test.info.full_name


def compute_paths(monitored_program):

    for monitored_method in monitored_program.all_methods():
        paths = compute_paths_for_method(monitored_method)
        monitored_method.paths = paths
        monitored_method.total_paths = len(paths)


def compute_paths_for_method(monitored_method):
    """Rank the paths of a method by how many calls run them (the HTML report shows the rank)."""

    for call in monitored_method.calls:
        call.path = None

    most_common_run_lines = Analysis(monitored_method).most_common_run_lines()
    path_pos = 1
    paths = []
    last_call_count = None

    for run_lines in most_common_run_lines:
        distinct_run_lines = run_lines[0]

        equivalent_calls = select_equivalent_calls(monitored_method, distinct_run_lines)

        # Paths with the same number of calls share the same position
        current_call_count = len(equivalent_calls)
        if last_call_count and current_call_count != last_call_count:
            path_pos += 1
        last_call_count = current_call_count

        path = MethodPath(path_pos, distinct_run_lines, equivalent_calls, monitored_method)
        path.call_ratio_f = format(path.call_ratio, '.2f')

        for call in equivalent_calls:
            call.path = path

        paths.append(path)
    return paths


def select_equivalent_calls(call_container, distinct_lines):
    calls = []
    for call in call_container.calls:
        if tuple(call.distinct_run_lines()) == tuple(distinct_lines):
            calls.append(call)
    return calls


def page_name(test_name):
    """File name of a test's HTML page (pytest parametrize ids can have any character)."""
    safe = re.sub(r'[^A-Za-z0-9._-]', '_', test_name)
    if safe == test_name:
        return safe
    # Different ids can become the same safe name, so add a short hash of the id
    return safe[:150] + '-' + hashlib.sha1(test_name.encode()).hexdigest()[:8]


class TestMethod:

    def __init__(self, name, calls, test_info):
        self.name = name
        self.page = page_name(name)
        self.calls = calls
        self.distinct_calls = self.group_calls()
        self.info = test_info
        # Ids of the other runs of the same test definition (set by deduplicate)
        self.copies = []

        # Distinct app methods called, distinct paths run in them, and calls made
        self.method_count = len({call.monitored_method.full_name for call in self.calls})
        self.path_count = len(self.distinct_calls)
        self.call_count = len(self.calls)

    def group_calls(self):
        """One call per distinct path (method and lines run), with call.count of its calls."""
        distinct_calls = {}
        for call in self.calls:
            call_id = call.monitored_method.full_name, tuple(call.distinct_run_lines())
            if call_id not in distinct_calls:
                distinct_calls[call_id] = call
                call.count = 1
            else:
                distinct_calls[call_id].count += 1

        distinct = sorted(distinct_calls.values(), key=lambda call: call.path.pos)
        # Anchor of each method section in the test page, so the path buttons can link to it
        for position, call in enumerate(distinct, start=1):
            call.anchor = f'call-{position}'
            call.title = f'{call.monitored_method.full_name}: path {call.path.pos}'
        return distinct
