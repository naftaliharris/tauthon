"""
Very minimal unittests for parts of the readline module.
"""
import os
import textwrap
import unittest
from test.test_support import run_unittest, import_module, unlink, TESTFN
from test.script_helper import assert_python_ok
from test.support.pty_helper import run_pty

# Skip tests if there is no readline module
readline = import_module('readline')

class TestHistoryManipulation (unittest.TestCase):
    """These tests were added to check that the libedit emulation on OSX and
    the "real" readline have the same interface for history manipulation.
    That's why the tests cover only a small subset of the interface.
    """

    @unittest.skipUnless(hasattr(readline, "clear_history"),
                         "The history update test cannot be run because the "
                         "clear_history method is not available.")
    def testHistoryUpdates(self):
        readline.clear_history()

        readline.add_history("first line")
        readline.add_history("second line")

        self.assertEqual(readline.get_history_item(0), None)
        self.assertEqual(readline.get_history_item(1), "first line")
        self.assertEqual(readline.get_history_item(2), "second line")

        readline.replace_history_item(0, "replaced line")
        self.assertEqual(readline.get_history_item(0), None)
        self.assertEqual(readline.get_history_item(1), "replaced line")
        self.assertEqual(readline.get_history_item(2), "second line")

        self.assertEqual(readline.get_current_history_length(), 2)

        readline.remove_history_item(0)
        self.assertEqual(readline.get_history_item(0), None)
        self.assertEqual(readline.get_history_item(1), "second line")

        self.assertEqual(readline.get_current_history_length(), 1)


class TestReadline(unittest.TestCase):

    @unittest.skipIf(readline._READLINE_VERSION < 0x0601
                     and readline.backend != "editline",
                     "not supported in this library version")
    def test_init(self):
        # Issue #19884: Ensure that the ANSI sequence "\033[1034h" is not
        # written into stdout when the readline module is imported and stdout
        # is redirected to a pipe.
        rc, stdout, stderr = assert_python_ok('-c', 'import readline',
                                              TERM='xterm-256color')
        self.assertEqual(stdout, b'')

    def test_backend(self):
        self.assertIn(readline.backend, ("readline", "editline"))


    def test_history_file_formats(self):
        # GNU readline writes plain lines, editline a cookie line and the
        # escapes of strvis(3); both libraries read both
        self.addCleanup(unlink, TESTFN)
        for content in ('first line\nx y\n',
                        '_HiStOrY_V2_\nfirst\\040line\nx\\040y\n'):
            with open(TESTFN, 'w') as f:
                f.write(content)
            readline.clear_history()
            readline.read_history_file(TESTFN)
            items = [readline.get_history_item(i) for i in
                     range(1, readline.get_current_history_length() + 1)]
            self.assertEqual(items, ['first line', 'x y'], content)
        readline.clear_history()

    def test_parse_and_bind_gnu_syntax(self):
        # the init file syntax of GNU readline binds the key with editline too
        script = textwrap.dedent("""
            import readline
            def complete(text, state):
                if state == 0 and text == 'compl':
                    return 'completion_ok'
            readline.set_completer(complete)
            readline.parse_and_bind(%r)
            print(raw_input())
        """)
        for line in ('tab: complete', '"\\t": complete', 'Control-i: complete'):
            output = run_pty(script % line, b"compl\t\n")
            self.assertIn(b'completion_ok', output, line)


def test_main():
    run_unittest(TestHistoryManipulation, TestReadline)

if __name__ == "__main__":
    test_main()
