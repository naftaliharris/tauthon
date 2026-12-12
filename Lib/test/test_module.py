# Test the module type
import unittest
from test.test_support import run_unittest, gc_collect

import sys
ModuleType = type(sys)

class ModuleTests(unittest.TestCase):
    def test_uninitialized(self):
        # An uninitialized module has no __dict__ or __name__,
        # and __doc__ is None
        foo = ModuleType.__new__(ModuleType)
        self.assertTrue(foo.__dict__ is None)
        self.assertRaises(SystemError, dir, foo)
        try:
            s = foo.__name__
            self.fail("__name__ = %s" % repr(s))
        except AttributeError:
            pass
        self.assertEqual(foo.__doc__, ModuleType.__doc__)

    def test_no_docstring(self):
        # Regularly initialized module, no docstring
        foo = ModuleType("foo")
        self.assertEqual(foo.__name__, "foo")
        self.assertEqual(foo.__doc__, None)
        self.assertEqual(foo.__dict__, {"__name__": "foo", "__doc__": None})

    def test_ascii_docstring(self):
        # ASCII docstring
        foo = ModuleType("foo", "foodoc")
        self.assertEqual(foo.__name__, "foo")
        self.assertEqual(foo.__doc__, "foodoc")
        self.assertEqual(foo.__dict__,
                         {"__name__": "foo", "__doc__": "foodoc"})

    def test_unicode_docstring(self):
        # Unicode docstring
        foo = ModuleType("foo", u"foodoc\u1234")
        self.assertEqual(foo.__name__, "foo")
        self.assertEqual(foo.__doc__, u"foodoc\u1234")
        self.assertEqual(foo.__dict__,
                         {"__name__": "foo", "__doc__": u"foodoc\u1234"})

    def test_reinit(self):
        # Reinitialization should not replace the __dict__
        foo = ModuleType("foo", u"foodoc\u1234")
        foo.bar = 42
        d = foo.__dict__
        foo.__init__("foo", "foodoc")
        self.assertEqual(foo.__name__, "foo")
        self.assertEqual(foo.__doc__, "foodoc")
        self.assertEqual(foo.bar, 42)
        self.assertEqual(foo.__dict__,
              {"__name__": "foo", "__doc__": "foodoc", "bar": 42})
        self.assertTrue(foo.__dict__ is d)

    @unittest.expectedFailure
    def test_dont_clear_dict(self):
        # See issue 7140.
        def f():
            foo = ModuleType("foo")
            foo.bar = 4
            return foo
        gc_collect()
        self.assertEqual(f().__dict__["bar"], 4)

    def test_clear_dict_in_ref_cycle(self):
        destroyed = []
        m = ModuleType("foo")
        m.destroyed = destroyed
        s = """class A:
    def __del__(self, destroyed=destroyed):
        destroyed.append(1)
a = A()"""
        exec(s, m.__dict__)
        del m
        gc_collect()
        self.assertEqual(destroyed, [1])

    def test_module_getattr(self):
        import test.good_getattr as gga
        from test.good_getattr import test
        self.assertEqual(test, "There is test")
        self.assertEqual(gga.x, 1)
        self.assertEqual(gga.y, 2)
        with self.assertRaisesRegex(AttributeError,
                                    "Deprecated, use whatever instead"):
            gga.yolo
        self.assertEqual(gga.whatever, "There is whatever")
        del sys.modules['test.good_getattr']

    def test_module_getattr_errors(self):
        import test.bad_getattr as bga
        from test import bad_getattr2
        self.assertEqual(bga.x, 1)
        self.assertEqual(bad_getattr2.x, 1)
        with self.assertRaises(TypeError):
            bga.nope
        with self.assertRaises(TypeError):
            bad_getattr2.nope
        del sys.modules['test.bad_getattr']
        if 'test.bad_getattr2' in sys.modules:
            del sys.modules['test.bad_getattr2']

    def test_module_dir(self):
        import test.good_getattr as gga
        self.assertEqual(dir(gga), ['a', 'b', 'c'])
        del sys.modules['test.good_getattr']

    def test_module_dir_errors(self):
        import test.bad_getattr as bga
        from test import bad_getattr2
        with self.assertRaises(TypeError):
            dir(bga)
        with self.assertRaises(TypeError):
            dir(bad_getattr2)
        del sys.modules['test.bad_getattr']
        if 'test.bad_getattr2' in sys.modules:
            del sys.modules['test.bad_getattr2']

    def test_module_getattr_none(self):
        # Python 2 sets the names of a module to None when it clears it at
        # shutdown, after which a missing name raises AttributeError
        m = ModuleType("m")
        m.__getattr__ = m.__dir__ = None
        self.assertEqual(getattr(m, 'x', 'default'), 'default')
        self.assertIn('__getattr__', dir(m))

    def test_module_getattr_names(self):
        # every kind of name that a module and its type do not have goes
        # to __getattr__, and the attributes of the type stay as they are
        class Sub(ModuleType):
            prop = property(lambda self: 'prop')
        for m in ModuleType("m"), Sub("s"):
            m.__getattr__ = lambda name: 'lazy ' + name
            for name in 'x', '_x', '__x__', u'y':
                self.assertEqual(getattr(m, name), 'lazy ' + name)
                self.assertEqual(ModuleType.__getattribute__(m, name),
                                 'lazy ' + name)
            self.assertIs(m.__dict__, vars(m))
            self.assertIs(m.__class__, type(m))
            del m.__getattr__
            with self.assertRaisesRegexp(AttributeError,
                                         "^'%s' object has no attribute 'x'$"
                                         % type(m).__name__):
                m.x
        self.assertEqual(Sub("s").prop, 'prop')

    def test_module_getattr_descriptors(self):
        # as in the generic lookup, data descriptors of the type come before
        # the dict and the dict before the other attributes of the type, and
        # an AttributeError of a descriptor goes to __getattr__
        class Sub(ModuleType):
            def meth(self):
                return 'meth'
            @property
            def prop(self):
                raise AttributeError('prop')
        s = Sub("s")
        s.__dict__['__class__'] = 'dict'
        self.assertIs(s.__class__, Sub)
        self.assertEqual(s.meth(), 'meth')
        s.meth = lambda: 'dict'
        self.assertEqual(s.meth(), 'dict')
        self.assertRaises(AttributeError, getattr, s, 'prop')
        s.__getattr__ = None
        self.assertRaisesRegexp(AttributeError, '^prop$', getattr, s, 'prop')
        s.__getattr__ = lambda name: 'lazy ' + name
        self.assertEqual(s.prop, 'lazy prop')
        Sub.prop = property(lambda self: 1 // 0)
        self.assertRaises(ZeroDivisionError, getattr, s, 'prop')
        self.assertRaises(TypeError, ModuleType.__getattribute__, s, 1)
        m = ModuleType("m")
        del m.__doc__
        self.assertEqual(m.__doc__, ModuleType.__doc__)

    def test_module_subclass_getattr(self):
        # a module subclass with __getattr__ of its own asks the module's
        # __getattr__ first, as in Python 3
        class Sub(ModuleType):
            def __getattr__(self, name):
                return 'class ' + name
        s = Sub("s")
        s.y = 1
        self.assertEqual((s.y, s.x), (1, 'class x'))
        s.__getattr__ = lambda name: 'module ' + name
        self.assertEqual(s.x, 'module x')

    def test_module_getattr_tricky(self):
        from test import bad_getattr3
        # these lookups should not crash
        with self.assertRaises(AttributeError):
            bad_getattr3.one
        with self.assertRaises(AttributeError):
            bad_getattr3.delgetattr
        if 'test.bad_getattr3' in sys.modules:
            del sys.modules['test.bad_getattr3']

    def test_module_getattr_error_del(self):
        # clearing the AttributeError may remove __getattr__ from the module
        # (a debug build shows a use after free reliably)
        class Error(AttributeError):
            def __del__(self):
                del s.__getattr__
        class Sub(ModuleType):
            @property
            def prop(self):
                raise Error('prop')
        s = Sub("s")
        s.__getattr__ = lambda name: 'lazy ' + name
        self.assertEqual(s.prop, 'lazy prop')
        self.assertNotIn('__getattr__', vars(s))

    def test_module_getattr_absent(self):
        # without __getattr__ a missing name gives Python 2.7's error
        m = ModuleType("m")
        with self.assertRaisesRegex(AttributeError,
                                    "^'module' object has no attribute 'x'$"):
            m.x
        self.assertFalse(hasattr(m, "x"))
        self.assertEqual(getattr(m, "x", 5), 5)


def test_main():
    run_unittest(ModuleTests)

if __name__ == '__main__':
    test_main()
