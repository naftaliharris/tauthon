import sys
import sysconfig
from test import test_support
import unittest

crypt = test_support.import_module('crypt')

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

class CryptTestCase(unittest.TestCase):

    def test_crypt(self):
        cr = crypt.crypt('mypassword', 'ab')
        if cr is not None:
            cr2 = crypt.crypt('mypassword', cr)
            self.assertEqual(cr2, cr)

    def test_methods(self):
        # every method gives the same hash on every system, from the C
        # library or from the copy of libxcrypt for the methods it lacks;
        # without the copy the system may lack some
        copy = sysconfig.get_config_var('WITH_LIBXCRYPT_COPY')
        for prefix, salt, expected in METHODS:
            result = crypt.crypt('password', salt)
            if not copy and (result is None or result[:1] == '*' or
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
    test_support.run_unittest(CryptTestCase)

if __name__ == "__main__":
    test_main()
