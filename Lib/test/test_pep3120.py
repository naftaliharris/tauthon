import ast
import imp
import marshal
import os
import py_compile
import runpy
import sys
import unittest
import zipfile
from test import test_support

class PEP3120Test(unittest.TestCase):

    def test_pep3120(self):
        self.assertEqual(
            u"Питон".encode("utf-8"),
            '\xd0\x9f\xd0\xb8\xd1\x82\xd0\xbe\xd0\xbd'
        )
        self.assertEqual(
            u"\П".encode("utf-8"),
            '\\\xd0\x9f'
        )

    def test_badsyntax(self):
        try:
            import test.badsyntax_pep3120
        except SyntaxError as msg:
            self.assert_(str(msg).find("Non-UTF-8 code starting with") >= 0)
        else:
            self.fail("expected exception didn't occur")

class SourceFileTest(unittest.TestCase):
    """The content of a source file is UTF-8 by default, however it is loaded"""

    # u"\xe4" written in UTF-8, without an encoding declaration
    source = 'x = u"\xc3\xa4"\n'
    expected = u'\xe4'

    def setUp(self):
        self.dir = test_support.TESTFN
        os.mkdir(self.dir)
        self.addCleanup(test_support.rmtree, self.dir)
        self.addCleanup(test_support.forget, 'pep3120mod')
        self.path = os.path.join(self.dir, 'pep3120mod.py')
        with open(self.path, 'wb') as f:
            f.write(self.source)

    def run_code(self, code):
        ns = {}
        exec code in ns
        return ns['x']

    def test_compile_string(self):
        # a string keeps its meaning of Python 2.7
        code = compile(self.source, '<string>', 'exec')
        self.assertEqual(self.run_code(code), u'\xc3\xa4')

    def test_compile_flag(self):
        code = compile(self.source, self.path, 'exec', ast.PyCF_DEFAULT_UTF8)
        self.assertEqual(self.run_code(code), self.expected)

    def test_compile_flag_declaration(self):
        # an encoding declaration still wins
        source = '# -*- coding: latin-1 -*-\nx = u"\xe4"\n'
        code = compile(source, self.path, 'exec', ast.PyCF_DEFAULT_UTF8)
        self.assertEqual(self.run_code(code), self.expected)

    def test_compile_flag_not_utf8(self):
        # source that is not UTF-8 keeps the meaning of Python 2.7
        source = 'x = u"\xe4"\n'
        code = compile(source, self.path, 'exec', ast.PyCF_DEFAULT_UTF8)
        self.assertEqual(self.run_code(code), u'\xe4')

    def test_run_path_not_utf8(self):
        with open(self.path, 'wb') as f:
            f.write('x = u"\xe4"\n')
        ns = runpy.run_path(self.path)
        self.assertEqual(ns['x'], u'\xe4')

    def test_py_compile(self):
        cfile = self.path + (__debug__ and 'c' or 'o')
        py_compile.compile(self.path, cfile, doraise=True)
        with open(cfile, 'rb') as f:
            self.assertEqual(f.read(4), imp.get_magic())
            f.read(4)
            code = marshal.load(f)
        self.assertEqual(self.run_code(code), self.expected)

    def test_run_path(self):
        ns = runpy.run_path(self.path)
        self.assertEqual(ns['x'], self.expected)

    def test_zipimport(self):
        zip_name = os.path.join(self.dir, 'pep3120.zip')
        with zipfile.ZipFile(zip_name, 'w') as z:
            z.writestr('pep3120mod.py', self.source)
        sys.path.insert(0, zip_name)
        self.addCleanup(sys.path.remove, zip_name)
        import pep3120mod
        self.assertEqual(pep3120mod.x, self.expected)


def test_main():
    test_support.run_unittest(PEP3120Test, SourceFileTest)

if __name__ == "__main__":
    test_main()
