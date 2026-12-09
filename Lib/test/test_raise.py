# Tests for raise ... from ... (PEP 3134, explicit part, and PEP 415),
# after TestCause of CPython 3.4's test_raise, and for with_traceback().

import pickle
import sys
import traceback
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


def get_tb():
    try:
        raise OSError()
    except:
        return sys.exc_info()[2]


class TestTraceback(unittest.TestCase):

    def test_accepts_traceback(self):
        # the traceback is that of sys.exc_info(): exceptions do not get
        # __traceback__ themselves
        tb = get_tb()
        try:
            raise IndexError().with_traceback(tb)
        except IndexError as e:
            exc_tb = sys.exc_info()[2]
            self.assertIs(e.__traceback__, tb)
        else:
            self.fail("No exception raised")
        self.assertIs(exc_tb, tb)

    def test_as_three_argument_raise(self):
        # code that takes with_traceback() when it is there, as Twisted
        # does, gets the traceback of "raise E, V, tb": the raising frame
        # is not added
        def reraise_with(e, tb):
            raise e.with_traceback(tb)
        def reraise_three(e, tb):
            raise type(e), e, tb
        tbs = []
        for reraise in reraise_with, reraise_three:
            tb = get_tb()
            try:
                reraise(IndexError(), tb)
            except IndexError:
                tbs.append(sys.exc_info()[2])
            self.assertIs(tbs[-1].tb_next, tb)
        self.assertEqual(traceback.extract_tb(tbs[0])[1:],
                         traceback.extract_tb(tbs[1])[1:])

    def test_raise_from_accepts_traceback(self):
        tb = get_tb()
        try:
            raise IndexError().with_traceback(tb) from None
        except IndexError:
            exc_tb = sys.exc_info()[2]
        # new syntax, so as in Python 3: the raising frame goes on top
        self.assertIs(exc_tb.tb_next, tb)

    def test_no_traceback_attribute(self):
        # Python 2 code keeps exceptions without __traceback__
        try:
            raise IndexError()
        except IndexError as e:
            self.assertFalse(hasattr(e, '__traceback__'))

    def test_other_traceback_attribute(self):
        # code for Python 2 and 3 sets __traceback__ to None to drop it
        e = IndexError()
        e.__traceback__ = None
        try:
            raise e
        except IndexError:
            self.assertIsNone(sys.exc_info()[2].tb_next)

    def test_explicit_traceback_wins(self):
        tb = get_tb()
        e = IndexError().with_traceback(get_tb())
        try:
            raise IndexError, e, tb
        except IndexError:
            self.assertIs(sys.exc_info()[2], tb)


class Classic:
    # an exception class of Python 2 that does not derive from BaseException
    pass


class TestClassicCause(unittest.TestCase):

    def test_classic_exception(self):
        try:
            try:
                1/0
            except ZeroDivisionError as e:
                raise Classic() from e
        except Classic as c:
            self.assertIsInstance(c.__cause__, ZeroDivisionError)
            self.assertTrue(c.__suppress_context__)
        else:
            self.fail("No exception raised")

    def test_classic_class(self):
        try:
            raise Classic from None
        except Classic as c:
            self.assertIsNone(c.__cause__)

    def test_classic_cause(self):
        try:
            try:
                raise Classic()
            except Classic as c:
                raise KeyError('k') from c
        except KeyError as e:
            self.assertIsInstance(e.__cause__, Classic)
            self.assertTrue(hasattr(e.__cause__, '__traceback__'))

    def test_reraise_classic_cause(self):
        # a classic cause keeps its traceback, and raising it goes on from
        # there, as for other exceptions and as "raise E, V, tb" does
        try:
            try:
                raise Classic()
            except Classic as c:
                raise KeyError('k') from c
        except KeyError as e:
            cause = e.__cause__
        try:
            raise cause
        except Classic:
            self.assertIs(sys.exc_info()[2], cause.__traceback__)

    def test_not_an_exception(self):
        with self.assertRaises(TypeError):
            raise 42 from None
        with self.assertRaises(TypeError):
            raise KeyError from 42

    def test_print(self):
        import traceback
        try:
            try:
                raise Classic()
            except Classic as c:
                raise Classic() from c
        except Classic:
            lines = traceback.format_exception(*sys.exc_info())
        text = ''.join(lines)
        self.assertEqual(text.count('Traceback (most recent call last)'), 2)
        self.assertIn('direct cause', text)

    def test_print_uncaught(self):
        # the C printer of uncaught exceptions follows the cause as well
        from test.script_helper import assert_python_failure
        code = ('class Classic: pass\n'
                'try:\n'
                '    1/0\n'
                'except ZeroDivisionError as e:\n'
                '    raise Classic() from e\n')
        rc, out, err = assert_python_failure('-c', code)
        self.assertIn('ZeroDivisionError', err)
        self.assertIn('direct cause', err)
        self.assertIn('Classic', err)


def test_main():
    test_support.run_unittest(TestCause, TestTraceback, TestClassicCause)

if __name__ == "__main__":
    test_main()
