import sys
import sysconfig
from test import test_support
from test.support.script_helper import assert_python_ok
import unittest

try:
    import crypt
    IMPORT_ERROR = None
except ImportError as ex:
    if sys.platform != 'win32':
        raise unittest.SkipTest(str(ex))
    crypt = None
    IMPORT_ERROR = str(ex)

# whether the module has the copy of libxcrypt, with which every method works
COPY = sysconfig.get_config_var('WITH_LIBXCRYPT_COPY')

# The hash of 'password' for each method, the same on every system
METHODS = [
    ('', 'ab', 'abJnggxhB/yWI'),
    ('_', '_J9..salt', '_J9..saltJW8FtKdEkNM'),
    ('$1$', '$1$saltsalt$', '$1$saltsalt$qjXMvbEw8oaL.CzflDtaK/'),
    ('$5$', '$5$saltsalt$',
     '$5$saltsalt$gOjOtoMpVhru2uyjeJSEc/JaLQWOXMNmlOnj6T4AtC.'),
    ('$6$', '$6$saltsalt$',
     '$6$saltsalt$qFmFH.bQmmtXzyBY0s9v7Oicd2z4XSIecDzlB5KiA2/jctKu9YterLp8'
     'wwnSq.qc.eoxqOmSuNp2xS0ktL3nh/'),
    ('$2b$', '$2b$04$' + 'a' * 22,
     '$2b$04$aaaaaaaaaaaaaaaaaaaaaOblT/EYRgvLJylJ1N6Cs.MKyXbwkUqYW'),
    ('$2a$', '$2a$04$' + 'a' * 22,
     '$2a$04$aaaaaaaaaaaaaaaaaaaaaOblT/EYRgvLJylJ1N6Cs.MKyXbwkUqYW'),
    # yescrypt and scrypt with little memory (1 and 2 MiB), for small
    # machines; Debian's defaults $y$j9T$ and $7$CU need 16 and 64 MiB
    ('$y$', '$y$j75$saltsaltsaltsalt$',
     '$y$j75$saltsaltsaltsalt$hI02SdBpr3mSssvBRd05Dwe0nTFc/hsy01KTxh646J.'),
    ('$7$', '$7$96..../....saltsalt$',
     '$7$96..../....saltsalt$T/vSNJAwkM3rFx5DKIZRAzuV5iQEw36iZFmomHgjcKD'),
    ('$gy$', '$gy$j75$saltsaltsaltsalt$',
     '$gy$j75$saltsaltsaltsalt$ay0RnPzeHnpJWVwfMGx3wS3yP/c5bVfWY9qMfl56DD8'),
    ('$sha1$', '$sha1$480$saltsalt$',
     '$sha1$480$saltsalt$Iyzv72Eblf62eEW1vG1Gyq1Pj5XO'),
    ('$md5$', '$md5$saltsalt$', '$md5$saltsalt$$AtJ19OQz0FYM2k.rKgVnV.'),
    ('$3$', '$3$', '$3$$8846f7eaee8fb117ad06bdd830b7586c'),
]

@unittest.skipUnless(sys.platform == 'win32', 'This should only run on windows')
@unittest.skipIf(crypt, 'import succeeded')
class TestWhyCryptDidNotImport(unittest.TestCase):

    def test_import_failure_message(self):
        self.assertIn('not supported', IMPORT_ERROR)


@unittest.skipUnless(crypt, 'crypt module is required')
class CryptTestCase(unittest.TestCase):

    def test_crypt(self):
        cr = crypt.crypt('mypassword')
        cr2 = crypt.crypt('mypassword', cr)
        self.assertEqual(cr2, cr)
        cr = crypt.crypt('mypassword', 'ab')
        if cr is not None:
            cr2 = crypt.crypt('mypassword', cr)
            self.assertEqual(cr2, cr)

    def test_salt(self):
        self.assertEqual(len(crypt._saltchars), 64)
        for method in crypt.methods:
            salt = crypt.mksalt(method)
            self.assertIn(len(salt) - method.salt_chars, {0, 1, 3, 4, 6, 7})
            if method.ident:
                self.assertIn(method.ident, salt[:len(salt)-method.salt_chars])

    def test_saltedcrypt(self):
        for method in crypt.methods:
            cr = crypt.crypt('assword', method)
            self.assertEqual(len(cr), method.total_size)
            cr2 = crypt.crypt('assword', cr)
            self.assertEqual(cr2, cr)
            cr = crypt.crypt('assword', crypt.mksalt(method))
            self.assertEqual(len(cr), method.total_size)

    def test_methods(self):
        self.assertTrue(len(crypt.methods) >= 1)
        if COPY:
            self.assertEqual(crypt.methods,
                             [crypt.METHOD_SHA512, crypt.METHOD_SHA256,
                              crypt.METHOD_BLOWFISH, crypt.METHOD_MD5,
                              crypt.METHOD_CRYPT])
        elif sys.platform.startswith('openbsd'):
            self.assertEqual(crypt.methods, [crypt.METHOD_BLOWFISH])
        else:
            self.assertEqual(crypt.methods[-1], crypt.METHOD_CRYPT)

    def test_default(self):
        # new hashes use the strongest method the C library has itself, so
        # that the system's own tools check them: bcrypt on the BSDs that
        # lack SHA-crypt, also with the copy of libxcrypt
        salt = crypt.mksalt()
        if sys.platform.startswith(('openbsd', 'netbsd')):
            self.assertEqual(crypt._default, crypt.METHOD_BLOWFISH)
        elif COPY:
            self.assertEqual(crypt._default, crypt.METHOD_SHA512)
        else:
            self.assertEqual(crypt._default, crypt.methods[0])
        self.assertTrue(salt.startswith('$%s$' % crypt._default.ident))
        hashed = crypt.crypt('mypassword')
        self.assertTrue(hashed.startswith('$%s$' % crypt._default.ident))
        self.assertEqual(crypt.crypt('mypassword', hashed), hashed)

    @unittest.skipUnless(
        crypt
        and (
            crypt.METHOD_SHA256 in crypt.methods or crypt.METHOD_SHA512 in crypt.methods
        ),
        'requires support of SHA-2',
    )
    def test_sha2_rounds(self):
        for method in (crypt.METHOD_SHA256, crypt.METHOD_SHA512):
            for rounds in 1000, 10_000, 100_000:
                salt = crypt.mksalt(method, rounds=rounds)
                self.assertIn('$rounds=%d$' % rounds, salt)
                self.assertEqual(len(salt) - method.salt_chars,
                                 11 + len(str(rounds)))
                cr = crypt.crypt('mypassword', salt)
                self.assertTrue(cr)
                cr2 = crypt.crypt('mypassword', cr)
                self.assertEqual(cr2, cr)

    @unittest.skipUnless(
        crypt and crypt.METHOD_BLOWFISH in crypt.methods, 'requires support of Blowfish'
    )
    def test_blowfish_rounds(self):
        for log_rounds in range(4, 11):
            salt = crypt.mksalt(crypt.METHOD_BLOWFISH, rounds=1 << log_rounds)
            self.assertIn('$%02d$' % log_rounds, salt)
            self.assertIn(len(salt) - crypt.METHOD_BLOWFISH.salt_chars, {6, 7})
            cr = crypt.crypt('mypassword', salt)
            self.assertTrue(cr)
            cr2 = crypt.crypt('mypassword', cr)
            self.assertEqual(cr2, cr)

    def test_invalid_rounds(self):
        for method in (crypt.METHOD_SHA256, crypt.METHOD_SHA512,
                       crypt.METHOD_BLOWFISH):
            with self.assertRaises(TypeError):
                crypt.mksalt(method, rounds='4096')
            with self.assertRaises(TypeError):
                crypt.mksalt(method, rounds=4096.0)
            for rounds in (0, 1, -1, 1<<999):
                with self.assertRaises(ValueError):
                    crypt.mksalt(method, rounds=rounds)
        with self.assertRaises(ValueError):
            crypt.mksalt(crypt.METHOD_BLOWFISH, rounds=1000)
        for method in (crypt.METHOD_CRYPT, crypt.METHOD_MD5):
            with self.assertRaisesRegex(ValueError, 'support'):
                crypt.mksalt(method, rounds=4096)

    def test_lazy(self):
        # crypt() with a salt, as Python 2 code calls it, probes no methods
        # and imports neither random nor collections; the names of Python 3
        # come when they are first used
        assert_python_ok('-S', '-c', """if 1:
            import sys
            before = set(sys.modules)
            import crypt
            crypt.crypt('mypassword', 'ab')
            assert 'methods' not in vars(crypt)
            new = set(sys.modules) - before
            assert not new & {'random', 'collections', 'string', 're'}, new
            from crypt import METHOD_SHA512
            assert crypt.methods and 'mksalt' in dir(crypt)
            assert crypt.METHOD_SHA512 is METHOD_SHA512
            """)

    def test_hashes(self):
        # every method gives the same hash on every system, from the C
        # library or from the copy of libxcrypt for the methods it lacks;
        # without the copy the system may lack some
        for prefix, salt, expected in METHODS:
            result = crypt.crypt('password', salt)
            if not COPY and (result is None or result[:1] == '*' or
                             not result.startswith(prefix)):
                continue
            self.assertEqual(result, expected, salt)
            self.assertEqual(crypt.crypt('password', result), expected, salt)

    @unittest.skipUnless(COPY, 'the C library decides')
    def test_failure_token(self):
        # a salt that no method knows gives libxcrypt's failure token, as on
        # glibc systems, not None or musl's DES hash of its first characters
        self.assertEqual(crypt.crypt('password', '$9$unknown$'), '*0')
        self.assertEqual(crypt.crypt('password', '*0'), '*1')


def test_main():
    test_support.run_unittest(TestWhyCryptDidNotImport, CryptTestCase)

if __name__ == "__main__":
    test_main()
