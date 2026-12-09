"""Tauthon runs the .pyc files of Python 2.7, with or without their source.

CODE_27 is the marshalled code object that CPython 2.7.18 compiles from
this module as py27mod.py:

    # Compiled by CPython 2.7.18 for test_pyc27
    class Meta(type):
        def __new__(mcls, name, bases, ns):
            ns['tagged'] = True
            return type.__new__(mcls, name, bases, ns)

    class Classic:
        x = 1

    class New(object):
        __metaclass__ = Meta
        def method(self):
            with Ctx() as c:
                return c

    class Ctx(object):
        log = []
        def __enter__(self):
            Ctx.log.append('enter')
            return 'ctx'
        def __exit__(self, *exc):
            Ctx.log.append(exc[0] and exc[0].__name__)
            return exc[0] is KeyError

    def with_return():
        for i in range(3):
            with Ctx():
                if i == 1:
                    return i

    def with_swallowed():
        with Ctx():
            raise KeyError('swallowed')
        return 'after'

    def with_raised():
        with Ctx():
            raise ValueError('raised')

    RESULT = (Classic.x, New.tagged, type(New).__name__, New().method(),
              with_return(), with_swallowed())
"""

import base64
import imp
import marshal
import modulefinder
import os
import pkgutil
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from test import test_support, script_helper

MAGIC_27 = struct.pack('<H', 62211) + b'\r\n'

CODE_27 = base64.decodestring(b"""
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
""")


class Pyc27Test(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.addCleanup(sys.modules.pop, 'py27mod', None)
        self.mtime = int(time.time())

    def write_pyc(self, path):
        with open(path, 'wb') as f:
            f.write(MAGIC_27 + struct.pack('<i', self.mtime) + CODE_27)

    def check_module(self, mod):
        self.assertEqual(mod.RESULT, (1, True, 'Meta', 'ctx', 1, 'after'))
        self.assertEqual(mod.Ctx.log,
                         ['enter', None, 'enter', None, 'enter', None,
                          'enter', 'KeyError'])
        self.assertRaises(ValueError, mod.with_raised)
        self.assertEqual(mod.Ctx.log[-1], 'ValueError')
        self.assertEqual(mod.New.method.__code__.co_kwonlyargcount, 0)

    def test_import_without_source(self):
        self.write_pyc(os.path.join(self.dir, 'py27mod.pyc'))
        sys.path.insert(0, self.dir)
        self.addCleanup(sys.path.remove, self.dir)
        import py27mod
        self.check_module(py27mod)

    def test_import_with_source(self):
        # a .pyc of Python 2.7 that matches its source is used, not rewritten
        source = os.path.join(self.dir, 'py27mod.py')
        with open(source, 'w') as f:
            f.write(__doc__.split('\n\n', 2)[2].rsplit('\n', 1)[0]
                    .replace('\n    ', '\n').lstrip())
        os.utime(source, (self.mtime, self.mtime))
        self.write_pyc(source + 'c')
        sys.path.insert(0, self.dir)
        self.addCleanup(sys.path.remove, self.dir)
        import py27mod
        self.check_module(py27mod)
        with open(source + 'c', 'rb') as f:
            self.assertEqual(f.read(4), MAGIC_27)

    def test_zipimport(self):
        pyc = os.path.join(self.dir, 'py27mod.pyc')
        self.write_pyc(pyc)
        archive = os.path.join(self.dir, 'mods.zip')
        with zipfile.ZipFile(archive, 'w') as z:
            z.write(pyc, 'py27mod.pyc')
        os.remove(pyc)
        sys.path.insert(0, archive)
        self.addCleanup(sys.path.remove, archive)
        import py27mod
        self.check_module(py27mod)

    def test_load_compiled(self):
        pyc = os.path.join(self.dir, 'py27mod.pyc')
        self.write_pyc(pyc)
        self.check_module(imp.load_compiled('py27mod', pyc))

    def test_run_pyc(self):
        pyc = os.path.join(self.dir, 'py27mod.pyc')
        self.write_pyc(pyc)
        rc, out, err = script_helper.assert_python_ok(pyc)
        self.assertEqual(rc, 0)

    def test_run_module(self):
        # python -m, through runpy and pkgutil, without the source
        self.write_pyc(os.path.join(self.dir, 'py27mod.pyc'))
        p = subprocess.Popen([sys.executable, '-E', '-c',
                              'import runpy; m = runpy.run_module("py27mod"); '
                              'print m["RESULT"]'],
                             stdout=subprocess.PIPE, cwd=self.dir)
        out = p.communicate()[0]
        self.assertEqual(p.returncode, 0)
        self.assertEqual(out.strip(), "(1, True, 'Meta', 'ctx', 1, 'after')")
        rc = subprocess.call([sys.executable, '-E', '-m', 'py27mod'],
                             cwd=self.dir)
        self.assertEqual(rc, 0)

    def test_pkgutil_and_modulefinder(self):
        self.write_pyc(os.path.join(self.dir, 'py27mod.pyc'))
        sys.path.insert(0, self.dir)
        self.addCleanup(sys.path.remove, self.dir)
        code = pkgutil.get_loader('py27mod').get_code('py27mod')
        self.assertEqual(code.co_filename, 'py27mod.py')
        finder = modulefinder.ModuleFinder(path=[self.dir])
        finder.import_hook('py27mod')
        self.assertIn('py27mod', finder.modules)

    def test_exec_code(self):
        # the bytecode of 2.7, read by marshal (see test_marshal), runs
        ns = {}
        exec marshal.loads(CODE_27) in ns
        self.assertEqual(ns['RESULT'], (1, True, 'Meta', 'ctx', 1, 'after'))

    def test_own_magic(self):
        # Tauthon writes its own .pyc files, with its own magic number
        self.assertNotEqual(imp.get_magic(), MAGIC_27)
        self.assertEqual(imp._get_magic27(), MAGIC_27)


def test_main():
    test_support.run_unittest(Pyc27Test)

if __name__ == '__main__':
    test_main()
