# Run the _testcapi module tests (tests for the Python/C API):  by defn,
# these are all functions _testcapi exports whose name begins with 'test_'.

from __future__ import with_statement
import string
import sys
import time
import random
import unittest
from test import test_support as support
try:
    import thread
    import threading
except ImportError:
    thread = None
    threading = None
# Skip this test if the _testcapi module isn't available.
_testcapi = support.import_module('_testcapi')

class CAPITest(unittest.TestCase):

    def test_buildvalue_N(self):
        _testcapi.test_buildvalue_N()

    def test_type_of_python_27(self):
        # a type built with the headers of Python 2.7 ends before
        # tp_as_async and nb_matrix_multiply; the interpreter stops if it
        # uses the slots that py27Type has there
        t = _testcapi.py27Type
        self.assertFalse(t.__flags__ & (1 << 11))
        for name in ('__matmul__', '__rmatmul__', '__imatmul__',
                     '__await__', '__aiter__', '__anext__'):
            self.assertFalse(hasattr(t, name), name)
        x = t()
        with self.assertRaises(TypeError):
            x @ x
        with self.assertRaises(TypeError):
            x @= x
        class Sub(t):
            pass
        with self.assertRaises(TypeError):
            Sub() @ Sub()
        with self.assertRaises(TypeError):
            1 @ t()
        exec("async def wait(o):\n    await o\n", globals())
        with self.assertRaises(TypeError):
            wait(t()).send(None)
        class Matmul(t):
            def __matmul__(self, other):
                return 42
        self.assertEqual(Matmul() @ 1, 42)

    def test_metatype_of_python_27(self):
        # SIP and Shiboken keep their own fields behind the PyHeapTypeObject
        # of Python 2.7 and fill its slots at the offsets of 2.7, so the
        # types that such a metatype makes have the layout of 2.7
        class Meta(_testcapi.py27Meta):
            pass
        for meta in _testcapi.py27Meta, Meta:
            C = meta('C', (object,), {'__slots__': ('a', 'b')})
            self.assertFalse(C.__flags__ & (1 << 11))
            self.assertEqual(C.__name__, 'C')
            self.assertEqual(C.fields(), (2, 7))
            c = C()
            c.a = 1
            c.b = [c]
            self.assertEqual(c + c, 'nb_add of py27Meta')
            class D(C):
                __slots__ = ('d',)
                def __len__(self):
                    return 3
                def __getitem__(self, i):
                    return i * 2
                def __sub__(self, other):
                    return 'D.__sub__'
            self.assertIs(type(D), meta)
            d = D()
            d.d = d
            self.assertEqual((len(d), d[4], d - 1, d + d),
                             (3, 8, 'D.__sub__', 'nb_add of py27Meta'))
            D.__name__ = 'E'
            self.assertEqual((D.__name__, D.fields()), ('E', (2, 7)))
            D.__sub__ = lambda self, other: 'new __sub__'
            self.assertEqual((d - 1, D.fields()), ('new __sub__', (2, 7)))
            del C, D, c, d
            support.gc_collect()

    def test_metatype_of_python_27_tauthon_slots(self):
        # the classes of such a metatype keep the slots for "@" and "await"
        # behind their members
        class Await(object):
            def __await__(self):
                return iter([1, 2])
        C = _testcapi.py27Meta('C', (Await,), {
            '__matmul__': lambda self, other: 'C @',
            '__aiter__': lambda self: self,
            '__slots__': ('a',)})
        self.assertEqual(C.__flags__ & (1 << 11 | 1 << 15), 1 << 15)
        class D(C):
            __slots__ = ('d',)
            def __imatmul__(self, other):
                return 'D @='
            def __anext__(self):
                raise StopAsyncIteration
        c, d = C(), D()
        d.d = d
        self.assertEqual((c @ c, d @ 1), ('C @', 'C @'))
        x = d
        x @= 2
        self.assertEqual(x, 'D @=')
        exec("async def run(o, it):\n"
             "    got = [await o]\n"
             "    async for v in it:\n"
             "        got.append(v)\n"
             "    return got\n", globals())
        coro, sent = run(c, d), []
        with self.assertRaises(StopIteration) as cm:
            while True:
                sent.append(coro.send(None))
        self.assertEqual((sent, cm.exception.args), ([1, 2], ([None],)))
        C.__matmul__ = lambda self, other: 'new @'
        self.assertEqual((c @ c, d @ d), ('new @', 'new @'))
        del C.__matmul__
        with self.assertRaises(TypeError):
            c @ c
        self.assertEqual((C.fields(), D.fields()), ((2, 7), (2, 7)))


@unittest.skipUnless(threading, 'Threading required for this test.')
class TestPendingCalls(unittest.TestCase):

    def pendingcalls_submit(self, l, n):
        def callback():
            #this function can be interrupted by thread switching so let's
            #use an atomic operation
            l.append(None)

        for i in range(n):
            time.sleep(random.random()*0.02) #0.01 secs on average
            #try submitting callback until successful.
            #rely on regular interrupt to flush queue if we are
            #unsuccessful.
            while True:
                if _testcapi._pending_threadfunc(callback):
                    break;

    def pendingcalls_wait(self, l, n, context = None):
        #now, stick around until l[0] has grown to 10
        count = 0;
        while len(l) != n:
            #this busy loop is where we expect to be interrupted to
            #run our callbacks.  Note that callbacks are only run on the
            #main thread
            if False and support.verbose:
                print "(%i)"%(len(l),),
            for i in xrange(1000):
                a = i*i
            if context and not context.event.is_set():
                continue
            count += 1
            self.assertTrue(count < 10000,
                "timeout waiting for %i callbacks, got %i"%(n, len(l)))
        if False and support.verbose:
            print "(%i)"%(len(l),)

    def test_pendingcalls_threaded(self):
        #do every callback on a separate thread
        n = 32 #total callbacks
        threads = []
        class foo(object):pass
        context = foo()
        context.l = []
        context.n = 2 #submits per thread
        context.nThreads = n // context.n
        context.nFinished = 0
        context.lock = threading.Lock()
        context.event = threading.Event()

        threads = [threading.Thread(target=self.pendingcalls_thread,
                                    args=(context,))
                   for i in range(context.nThreads)]
        with support.start_threads(threads):
            self.pendingcalls_wait(context.l, n, context)

    def pendingcalls_thread(self, context):
        try:
            self.pendingcalls_submit(context.l, context.n)
        finally:
            with context.lock:
                context.nFinished += 1
                nFinished = context.nFinished
                if False and support.verbose:
                    print "finished threads: ", nFinished
            if nFinished == context.nThreads:
                context.event.set()

    def test_pendingcalls_non_threaded(self):
        #again, just using the main thread, likely they will all be dispatched at
        #once.  It is ok to ask for too many, because we loop until we find a slot.
        #the loop can be interrupted to dispatch.
        #there are only 32 dispatch slots, so we go for twice that!
        l = []
        n = 64
        self.pendingcalls_submit(l, n)
        self.pendingcalls_wait(l, n)


class TestGetIndices(unittest.TestCase):

    def test_get_indices(self):
        self.assertEqual(_testcapi.get_indices(slice(10L, 20, 1), 100), (0, 10, 20, 1))
        self.assertEqual(_testcapi.get_indices(slice(10.1, 20, 1), 100), None)
        self.assertEqual(_testcapi.get_indices(slice(10, 20L, 1), 100), (0, 10, 20, 1))
        self.assertEqual(_testcapi.get_indices(slice(10, 20.1, 1), 100), None)

        self.assertEqual(_testcapi.get_indices(slice(10L, 20, 1L), 100), (0, 10, 20, 1))
        self.assertEqual(_testcapi.get_indices(slice(10.1, 20, 1L), 100), None)
        self.assertEqual(_testcapi.get_indices(slice(10, 20L, 1L), 100), (0, 10, 20, 1))
        self.assertEqual(_testcapi.get_indices(slice(10, 20.1, 1L), 100), None)


@unittest.skipUnless(threading and thread, 'Threading required for this test.')
class TestThreadState(unittest.TestCase):

    @support.reap_threads
    def test_thread_state(self):
        # some extra thread-state tests driven via _testcapi
        def target():
            idents = []

            def callback():
                idents.append(thread.get_ident())

            _testcapi._test_thread_state(callback)
            a = b = callback
            time.sleep(1)
            # Check our main thread is in the list exactly 3 times.
            self.assertEqual(idents.count(thread.get_ident()), 3,
                             "Couldn't find main thread correctly in the list")

        target()
        t = threading.Thread(target=target)
        t.start()
        t.join()


class VersionForPy27ModulesTest(unittest.TestCase):

    def test_version(self):
        # Extension modules built for Python 2.7 call PySys_GetObject() and
        # Py_GetVersion() under their names of 2.7 and see 2.7.18, so that
        # their checks of the version pass; those built with Tauthon's
        # headers see Tauthon's version, as Python code does.
        version = _testcapi.get_version_py27()
        self.assertTrue(version.startswith('2.7.18 ('), version)
        self.assertEqual(version.split(' ', 1)[1],
                         sys.version.split(' ', 1)[1])
        self.assertEqual(_testcapi.sys_getobject_py27('version'), version)
        version_info = _testcapi.sys_getobject_py27('version_info')
        self.assertIs(type(version_info), type(sys.version_info))
        self.assertEqual(tuple(version_info), (2, 7, 18, 'final', 0))
        self.assertEqual(version_info.minor, 7)
        self.assertEqual(_testcapi.sys_getobject_py27('hexversion'),
                         0x020712f0)
        self.assertIs(_testcapi.sys_getobject_py27('path'), sys.path)
        self.assertIsNone(_testcapi.sys_getobject_py27('no such name'))
        self.assertNotEqual(sys.hexversion, 0x020712f0)


class Test_testcapi(unittest.TestCase):
    locals().update((name, getattr(_testcapi, name))
                    for name in dir(_testcapi)
                    if name.startswith('test_') and not name.endswith('_code'))


def test_main():
    support.run_unittest(CAPITest, TestPendingCalls,
                         TestThreadState, TestGetIndices, Test_testcapi,
                         VersionForPy27ModulesTest)

if __name__ == "__main__":
    test_main()
