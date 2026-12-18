import unittest
import os.path
import subprocess
import sys
from distutils.spawn import find_executable
from test import test_support
from ctypes import *
import ctypes.util
from ctypes.util import find_library
from ctypes.test import is_resource_enabled

if sys.platform == "win32":
    lib_gl = find_library("OpenGL32")
    lib_glu = find_library("Glu32")
    lib_gle = None
elif sys.platform == "darwin":
    lib_gl = lib_glu = find_library("OpenGL")
    lib_gle = None
else:
    lib_gl = find_library("GL")
    lib_glu = find_library("GLU")
    lib_gle = find_library("gle")

## print, for debugging
if is_resource_enabled("printing"):
    if lib_gl or lib_glu or lib_gle:
        print "OpenGL libraries:"
        for item in (("GL", lib_gl),
                     ("GLU", lib_glu),
                     ("gle", lib_gle)):
            print "\t", item


# On some systems, loading the OpenGL libraries needs the RTLD_GLOBAL mode.
class Test_OpenGL_libs(unittest.TestCase):
    def setUp(self):
        self.gl = self.glu = self.gle = None
        if lib_gl:
            try:
                self.gl = CDLL(lib_gl, mode=RTLD_GLOBAL)
            except OSError:
                pass
        if lib_glu:
            try:
                self.glu = CDLL(lib_glu, RTLD_GLOBAL)
            except OSError:
                pass
        if lib_gle:
            try:
                self.gle = CDLL(lib_gle)
            except OSError:
                pass

    def tearDown(self):
        self.gl = self.glu = self.gle = None

    @unittest.skipUnless(lib_gl, 'lib_gl not available')
    def test_gl(self):
        if self.gl:
            self.gl.glClearIndex

    @unittest.skipUnless(lib_glu, 'lib_glu not available')
    def test_glu(self):
        if self.glu:
            self.glu.gluBeginCurve

    @unittest.skipUnless(lib_gle, 'lib_gle not available')
    def test_gle(self):
        if self.gle:
            self.gle.gleGetJoinStyle

    def test_shell_injection(self):
        result = find_library('; echo Hello shell > ' + test_support.TESTFN)
        self.assertFalse(os.path.lexists(test_support.TESTFN))
        self.assertIsNone(result)

@unittest.skipUnless(sys.platform.startswith('linux'),
                     'Test only valid for Linux')
class FindLibraryLinux(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            with open(os.devnull, 'w') as devnull:
                p = subprocess.Popen(['ld', '--version'],
                                     stdout=subprocess.PIPE,
                                     stderr=devnull,
                                     universal_newlines=True)
                out, _ = p.communicate()
        except OSError:
            pass
        else:
            if out.startswith('mold '):
                # The mold linker is known to be incompatible with
                # the soft-deprecated ctypes.util.find_library
                # (which uses `ld -t`).
                raise unittest.SkipTest('Fails when ld is mold')

    def test_find_on_libpath(self):
        import shutil
        import tempfile

        try:
            with open(os.devnull, 'w') as devnull:
                p = subprocess.Popen(['gcc', '--version'],
                                     stdout=subprocess.PIPE, stderr=devnull)
                out, _ = p.communicate()
        except OSError:
            raise unittest.SkipTest('gcc, needed for test, not available')
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        # create an empty temporary file
        srcname = os.path.join(d, 'dummy.c')
        libname = 'py_ctypes_test_dummy'
        dstname = os.path.join(d, 'lib%s.so' % libname)
        with open(srcname, 'w') as f:
            pass
        self.assertTrue(os.path.exists(srcname))
        # compile the file to a shared library
        cmd = ['gcc', '-o', dstname, '--shared',
               '-Wl,-soname,lib%s.so' % libname, srcname]
        out = subprocess.check_output(cmd)
        self.assertTrue(os.path.exists(dstname))
        # now check that the .so can't be found (since not in
        # LD_LIBRARY_PATH)
        self.assertIsNone(find_library(libname))
        # now add the location to LD_LIBRARY_PATH
        with test_support.EnvironmentVarGuard() as env:
            KEY = 'LD_LIBRARY_PATH'
            if KEY not in env:
                v = d
            else:
                v = '%s:%s' % (env[KEY], d)
            env.set(KEY, v)
            # now check that the .so can be found (since in
            # LD_LIBRARY_PATH)
            self.assertEqual(find_library(libname), 'lib%s.so' % libname)

    @unittest.skipUnless(find_executable('gcc') or find_executable('cc'),
                         'needs gcc or cc')
    def test_find_library_with_gcc(self):
        with test_support.swap_attr(ctypes.util, "_findSoname_ldconfig", lambda *args: None):
            self.assertNotEqual(find_library('c'), None)

    @unittest.skipUnless(find_executable('ld'), 'needs ld')
    def test_find_library_with_ld(self):
        with test_support.swap_attr(ctypes.util, "_findSoname_ldconfig", lambda *args: None), \
             test_support.swap_attr(ctypes.util, "_findLib_gcc", lambda *args: None):
            self.assertNotEqual(find_library('c'), None)

    def test_gh114257(self):
        self.assertIsNone(find_library("libc"))


if __name__ == "__main__":
    unittest.main()
