import unittest
from types import SimpleNamespace

from tom_detector.runner import (deduplicate, has_ignored_caller, is_direct, is_ignored, is_reported,
                                 lines_of_code)

TEST = 'test_calendar.CalendarTestCase.test_setfirstweekday'
APP = {'calendar.setfirstweekday', 'collections.Counter.__init__', 'collections.Counter.update'}


def call(*stack):
    """A call made by TEST, with this call stack (outermost first; the call itself is last)."""
    return SimpleNamespace(test=TEST, call_stack=('unittest.main', TEST) + stack)


class TestIsDirect(unittest.TestCase):

    def test_called_by_the_test(self):
        self.assertTrue(is_direct(call('setfirstweekday'), APP))

    def test_called_through_the_test_framework(self):
        stack = ('unittest.case.TestCase.assertRaises',
                 'unittest.case._AssertRaisesBaseContext.handle', 'setfirstweekday')
        self.assertTrue(is_direct(call(*stack), APP))

    def test_called_through_a_test_helper(self):
        stack = ('test_pathlib.PurePathTest._check_parse_path', '_parse_path')
        self.assertTrue(is_direct(call(*stack), APP))

    def test_called_inside_another_sut_method(self):
        self.assertFalse(is_direct(call('collections.Counter.__init__', 'update'), APP))

    def test_called_inside_a_sut_method_called_through_the_framework(self):
        stack = ('unittest.case.TestCase.assertRaises', 'collections.Counter.__init__', 'update')
        self.assertFalse(is_direct(call(*stack), APP))

    def test_frames_above_the_test_do_not_count(self):
        # A SUT method above the test in the stack (e.g. a SUT runner that runs the tests)
        c = SimpleNamespace(test=TEST, call_stack=('collections.Counter.update', TEST, 'setfirstweekday'))
        self.assertTrue(is_direct(c, APP))


class TestIsIgnored(unittest.TestCase):

    def method(self, full_name):
        return SimpleNamespace(full_name=full_name)

    def test_getitem_is_ignored(self):
        self.assertTrue(is_ignored(self.method('calendar._localized_month.__getitem__')))

    def test_subclasshook_is_ignored(self):
        self.assertTrue(is_ignored(self.method('collections.abc.Hashable.__subclasshook__')))

    def test_other_methods_are_not(self):
        self.assertFalse(is_ignored(self.method('calendar.setfirstweekday')))
        self.assertFalse(is_ignored(self.method('argparse.Namespace.__init__')))
        self.assertFalse(is_ignored(self.method('pkg.mod.my__getitem__')))


class TestHasIgnoredCaller(unittest.TestCase):

    def test_warningregistry_probe_by_assert_warns(self):
        c = call('unittest.case._AssertWarnsContext.__enter__', '__getattr__')
        self.assertTrue(has_ignored_caller(c))

    def test_call_inside_an_assert_warns_block(self):
        # The test's own call, made while assertWarns is active, is not made by __enter__
        self.assertFalse(has_ignored_caller(call('__getattr__')))

    def test_assert_raises_is_not_ignored(self):
        stack = ('unittest.case.TestCase.assertRaises',
                 'unittest.case._AssertRaisesBaseContext.handle', 'setfirstweekday')
        self.assertFalse(has_ignored_caller(call(*stack)))



class TestIsReported(unittest.TestCase):

    def make_test(self, method_count=1, path_count=2, code='def test_x(self):\n    f(1)\n    f(2)\n'):
        return SimpleNamespace(method_count=method_count, path_count=path_count,
                               info=SimpleNamespace(code=code))

    def test_one_method_two_paths(self):
        self.assertTrue(is_reported(self.make_test()))

    def test_one_path(self):
        self.assertFalse(is_reported(self.make_test(path_count=1)))

    def test_two_methods(self):
        self.assertFalse(is_reported(self.make_test(method_count=2)))

    def test_decorated(self):
        code = "@support.subTests('x', [1, 2])\ndef test_x(self, x):\n    f(x)\n"
        self.assertFalse(is_reported(self.make_test(code=code)))

    def test_decorated_and_indented(self):
        code = "    @unittest.skipUnless(cond, 'reason')\n    def test_x(self):\n        f(1)\n"
        self.assertFalse(is_reported(self.make_test(code=code)))

    def test_one_line_of_code(self):
        code = 'def test_copy_dir(self):\n    self._test_copy_dir(shutil.copy)\n'
        self.assertFalse(is_reported(self.make_test(code=code)))

    def test_decorator_in_body_is_not_a_decorator(self):
        code = 'def test_x(self):\n    a = b @ c\n    f(a)\n'
        self.assertTrue(is_reported(self.make_test(code=code)))


class TestLinesOfCode(unittest.TestCase):

    def test_one_line(self):
        self.assertEqual(lines_of_code('def test_x(self):\n    f(1)\n'), 1)

    def test_indented_method(self):
        self.assertEqual(lines_of_code('    def test_x(self):\n        f(1)\n        f(2)\n'), 2)

    def test_docstring_blank_and_comment_lines_do_not_count(self):
        code = 'def test_x(self):\n    """Doc."""\n\n    # comment\n    f(1)\n'
        self.assertEqual(lines_of_code(code), 1)

    def test_statement_over_several_lines_counts_each(self):
        code = 'def test_x(self):\n    f(1,\n      2)\n'
        self.assertEqual(lines_of_code(code), 2)

    def test_loop(self):
        code = 'def test_x(self):\n    for x in [1, 2]:\n        f(x)\n'
        self.assertEqual(lines_of_code(code), 2)

    def test_multiline_string_at_column_0(self):
        code = '    def test_x(self):\n        s = """a\nb"""\n        f(s)\n'
        self.assertEqual(lines_of_code(code), 3)

    def test_unparsable_code(self):
        self.assertIsNone(lines_of_code('def test_x(self:\n'))
        self.assertIsNone(lines_of_code(None))


class TestDeduplicate(unittest.TestCase):

    LINK = 'def test_fileobj_link1(self):\n    self._test_fileobj_link("ustar/lnktype", "ustar/regtype")\n'

    def make_test(self, name, full_name, code=LINK):
        info = SimpleNamespace(full_name=full_name, code=code)
        return SimpleNamespace(name=name, info=info, copies=[])

    def names(self, tests):
        return [test.name for test in tests]

    def test_inherited_test_is_reported_once(self):
        defined = '__main__.UstarReadTest.test_fileobj_link1'
        tests = [self.make_test(defined, defined),
                 self.make_test('__main__.GzipUstarReadTest.test_fileobj_link1', defined),
                 self.make_test('__main__.Bz2UstarReadTest.test_fileobj_link1', defined)]
        kept = deduplicate(tests)
        self.assertEqual(self.names(kept), [defined])
        self.assertEqual(kept[0].copies, ['__main__.GzipUstarReadTest.test_fileobj_link1',
                                          '__main__.Bz2UstarReadTest.test_fileobj_link1'])

    def test_defining_class_is_kept_even_if_not_first(self):
        defined = '__main__.UstarReadTest.test_issue14160'
        tests = [self.make_test('__main__.LzmaUstarReadTest.test_issue14160', defined),
                 self.make_test(defined, defined)]
        kept = deduplicate(tests)
        self.assertEqual(self.names(kept), [defined])
        self.assertEqual(kept[0].copies, ['__main__.LzmaUstarReadTest.test_issue14160'])

    def test_first_copy_is_kept_if_defining_class_was_not_reported(self):
        # The test is defined in a mixin that is not a TestCase, so no id is its own
        mixin = 'test.test_mailbox.TestMailbox.test_get_bytes'
        tests = [self.make_test('test.test_mailbox.TestMH.test_get_bytes', mixin),
                 self.make_test('test.test_mailbox.TestMaildir.test_get_bytes', mixin)]
        kept = deduplicate(tests)
        self.assertEqual(self.names(kept), ['test.test_mailbox.TestMH.test_get_bytes'])
        self.assertEqual(kept[0].copies, ['test.test_mailbox.TestMaildir.test_get_bytes'])

    def test_different_tests_are_kept(self):
        tests = [self.make_test('m.A.test_x', 'm.A.test_x', code='def test_x(self): pass\n'),
                 self.make_test('m.A.test_y', 'm.A.test_y', code='def test_y(self): pass\n')]
        kept = deduplicate(tests)
        self.assertEqual(self.names(kept), ['m.A.test_x', 'm.A.test_y'])
        self.assertEqual([test.copies for test in kept], [[], []])

    def test_same_wrapper_name_but_different_code_are_kept(self):
        # A decorator without functools.wraps gives its tests the same full name
        wrapper = 'test.support.decorator.<locals>.wrapper'
        tests = [self.make_test('m.A.test_x', wrapper, code='def test_x(self): pass\n'),
                 self.make_test('m.A.test_y', wrapper, code='def test_y(self): pass\n')]
        self.assertEqual(self.names(deduplicate(tests)), ['m.A.test_x', 'm.A.test_y'])

    def test_pytest_parameters_are_kept(self):
        code = 'def test_x(value): pass\n'
        tests = [self.make_test('tests.test_m.test_x[1]', 'tests.test_m.test_x', code=code),
                 self.make_test('tests.test_m.test_x[2]', 'tests.test_m.test_x', code=code)]
        kept = deduplicate(tests)
        self.assertEqual(self.names(kept), ['tests.test_m.test_x[1]', 'tests.test_m.test_x[2]'])

    def test_pytest_inherited_parametrized_test(self):
        code = 'def test_x(self, value): pass\n'
        defined = 'tests.test_m.TestBase.test_x'
        tests = [self.make_test('tests.test_m.TestSub.test_x[1]', defined, code=code),
                 self.make_test('tests.test_m.TestBase.test_x[1]', defined, code=code)]
        kept = deduplicate(tests)
        self.assertEqual(self.names(kept), ['tests.test_m.TestBase.test_x[1]'])
        self.assertEqual(kept[0].copies, ['tests.test_m.TestSub.test_x[1]'])


if __name__ == '__main__':
    unittest.main()
