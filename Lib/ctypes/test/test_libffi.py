"""The libffi bundled with Tauthon stays private to _ctypes."""
import os
import sys
import sysconfig
import unittest
from ctypes import CDLL, Structure, byref, c_char_p, c_void_p, cast
from ctypes.util import find_library
from test.script_helper import assert_python_ok
import _ctypes


def bundled_libffi():
    # setup.py links the bundled libffi into _ctypes everywhere but on
    # Windows (libffi_msvc), macOS (the SDK's) and OpenBSD (the system's),
    # unless configure was given --with-system-ffi
    if (sys.platform in ('win32', 'darwin')
            or sys.platform.startswith('openbsd')):
        return False
    config_args = sysconfig.get_config_var('CONFIG_ARGS') or ''
    return '--with-system-ffi' not in config_args


class Dl_info(Structure):
    _fields_ = [('dli_fname', c_char_p), ('dli_fbase', c_void_p),
                ('dli_sname', c_char_p), ('dli_saddr', c_void_p)]


def library_file(name, function):
    """The path of the shared library name, for LD_PRELOAD, which NetBSD's
    dynamic linker takes only as a path.  dladdr() on one of its functions
    tells it, and where ctypes cannot call dladdr(), as on NetBSD, the
    directories of LD_LIBRARY_PATH."""
    try:
        dladdr = CDLL(None).dladdr
    except AttributeError:
        pass
    else:
        info = Dl_info()
        if dladdr(cast(getattr(CDLL(name), function), c_void_p),
                  byref(info)):
            return info.dli_fname
    for directory in os.environ.get('LD_LIBRARY_PATH', '').split(os.pathsep):
        path = os.path.join(directory, name)
        if directory and os.path.exists(path):
            return path
    return None


# what libffi.map.in exports from a shared libffi
LIBFFI_API = """
    ffi_type_void ffi_type_uint8 ffi_type_sint8 ffi_type_uint16
    ffi_type_sint16 ffi_type_uint32 ffi_type_sint32 ffi_type_uint64
    ffi_type_sint64 ffi_type_float ffi_type_double ffi_type_longdouble
    ffi_type_pointer ffi_type_complex_float ffi_type_complex_double
    ffi_type_complex_longdouble ffi_type_sint128 ffi_type_uint128
    ffi_call ffi_prep_cif ffi_prep_cif_var ffi_raw_call
    ffi_ptrarray_to_raw ffi_raw_to_ptrarray ffi_raw_size
    ffi_java_raw_call ffi_java_ptrarray_to_raw ffi_java_raw_to_ptrarray
    ffi_java_raw_size ffi_get_struct_offsets ffi_get_version
    ffi_get_version_number ffi_get_default_abi ffi_get_closure_size
    ffi_call_plan_alloc ffi_call_plan_invoke ffi_call_plan_free
    ffi_call_plan_size ffi_closure_alloc ffi_closure_free
    ffi_prep_closure ffi_prep_closure_loc ffi_prep_raw_closure
    ffi_prep_raw_closure_loc ffi_prep_java_raw_closure
    ffi_prep_java_raw_closure_loc ffi_call_go ffi_prep_go_closure
    """.split()


@unittest.skipUnless(bundled_libffi(), 'needs the bundled libffi')
@unittest.skipUnless(hasattr(_ctypes, '__file__'),
                     'needs _ctypes as a shared library')
class BundledLibffiTest(unittest.TestCase):

    def test_functions_not_exported(self):
        lib = CDLL(_ctypes.__file__)
        for name in LIBFFI_API:
            self.assertFalse(hasattr(lib, name), name)

    def test_other_libffi_loaded_first(self):
        # as in a program that loaded GLib, and with it the system's
        # libffi, before Python, callbacks still work.  Whether _ctypes
        # calls its own libffi is up to test_functions_not_exported, as
        # a libffi of the same ABI might work in its place.
        libffi = find_library('ffi')
        try:
            libffi = libffi and library_file(libffi, 'ffi_call')
        except OSError:
            # named, but not loadable here (another architecture)
            libffi = None
        if not libffi:
            self.skipTest('no other libffi found')
        if not find_library('c'):
            self.skipTest('could not find libc')
        code = '''if 1:
            from ctypes import *
            from ctypes.util import find_library
            libc = CDLL(find_library('c'))

            @CFUNCTYPE(c_int, POINTER(c_int), POINTER(c_int))
            def cmp_func(a, b):
                return a[0] - b[0]

            array = (c_int * 5)(5, 1, 99, 7, 33)
            libc.qsort(array, len(array), sizeof(c_int), cmp_func)
            print array[:]
            '''
        rc, out, err = assert_python_ok('-c', code, LD_PRELOAD=libffi)
        self.assertEqual(out.strip(), '[1, 5, 7, 33, 99]')


if __name__ == '__main__':
    unittest.main()
