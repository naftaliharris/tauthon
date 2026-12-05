# Tests for raise ... from ... (PEP 3134, explicit part, and PEP 415),
# after TestCause of CPython 3.4's test_raise.

import pickle
import sys
import unittest
from test import test_support


class TestCause(unittest.TestCase):

    def testCauseSyntax(self):
        try:
            try:
                try:
                    raise TypeError
                except Exception:
                    raise ValueError from None
            except ValueError as exc:
                self.assertIsNone(exc.__cause__)
                self.assertTrue(exc.__suppress_context__)
                exc.__suppress_context__ = False
                raise exc
        except ValueError as exc:
            e = exc

        self.assertIsNone(e.__cause__)
        self.assertFalse(e.__suppress_context__)

    def test_invalid_cause(self):
        try:
            raise IndexError from 5
        except TypeError as e:
            self.assertIn("exception cause", str(e))
        else:
            self.fail("No exception raised")

    def test_class_cause(self):
        try:
            raise IndexError from KeyError
        except IndexError as e:
            self.assertIsInstance(e.__cause__, KeyError)
        else:
            self.fail("No exception raised")

    def test_instance_cause(self):
        cause = KeyError()
        try:
            raise IndexError from cause
        except IndexError as e:
            self.assertTrue(e.__cause__ is cause)
        else:
            self.fail("No exception raised")

    def test_erroneous_cause(self):
        class MyException(Exception):
            def __init__(self):
                raise RuntimeError()

        try:
            raise IndexError from MyException
        except RuntimeError:
            pass
        else:
            self.fail("No exception raised")

    def test_old_style_exception(self):
        # raise ... from ... is new syntax and takes, as in Python 3,
        # exceptions derived from BaseException only
        class Old:
            pass
        try:
            raise Old from None
        except TypeError as e:
            self.assertIn("BaseException", str(e))
        else:
            self.fail("No exception raised")

    def test_attributes_only_from_raise_from(self):
        # as in Python 2.7, exceptions do not have the attributes of
        # exception chaining unless they are set
        e = ValueError()
        self.assertFalse(hasattr(e, '__cause__'))
        self.assertFalse(hasattr(e, '__suppress_context__'))
        self.assertFalse(hasattr(e, '__traceback__'))
        try:
            raise e from None
        except ValueError:
            pass
        self.assertEqual(sorted(vars(e)),
                         ['__cause__', '__suppress_context__'])

    def test_traceback_of_cause(self):
        # the cause being handled keeps its traceback for printing the
        # chain; one already set is kept
        def f():
            try:
                1/0
            except ZeroDivisionError as e:
                raise KeyError from e
        try:
            f()
        except KeyError as e:
            tb = e.__cause__.__traceback__
        self.assertEqual(tb.tb_frame.f_code.co_name, 'f')

        cause = ZeroDivisionError()
        cause.__traceback__ = None
        try:
            try:
                1/0
            except ZeroDivisionError:
                raise KeyError from cause
        except KeyError:
            pass
        self.assertIsNone(cause.__traceback__)

    def test_pickle(self):
        # a traceback cannot be pickled and is left out, as in Python 3
        try:
            try:
                1/0
            except ZeroDivisionError as e:
                raise KeyError('k') from e
        except KeyError as e:
            exc = e
        for proto in range(pickle.HIGHEST_PROTOCOL + 1):
            new = pickle.loads(pickle.dumps(exc, proto))
            self.assertIsInstance(new.__cause__, ZeroDivisionError)
            self.assertTrue(new.__suppress_context__)
            self.assertFalse(hasattr(new.__cause__, '__traceback__'))
        self.assertTrue(hasattr(exc.__cause__, '__traceback__'))


def test_main():
    test_support.run_unittest(TestCause)

if __name__ == "__main__":
    test_main()
