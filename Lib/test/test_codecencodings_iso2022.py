# Codec encoding tests for ISO 2022 encodings.

from test import test_support
from test import multibytecodec_support
import unittest

COMMON_CODEC_TESTS = (
        # invalid bytes
        (b'ab\xFFcd', 'replace', u'ab\uFFFDcd'),
        (b'ab\x1Bdef', 'replace', u'ab\x1Bdef'),
        (b'ab\x1B$def', 'replace', u'ab\uFFFD'),
    )

class Test_ISO2022_JP(multibytecodec_support.TestBase, unittest.TestCase):
    encoding = 'iso2022_jp'
    tstring = multibytecodec_support.load_teststring('iso2022_jp')
    codectests = COMMON_CODEC_TESTS + (
        (b'ab\x1BNdef', 'replace', u'ab\x1BNdef'),
        # there is no G1 in this encoding
        (b'ab\x1B$)Bdef', 'strict', None),
        (b'ab\x1B)Jdef', 'strict', None),
        (b'ab\x1B)Bdef', 'strict', None),
    )

class Test_ISO2022_JP2(multibytecodec_support.TestBase, unittest.TestCase):
    encoding = 'iso2022_jp_2'
    tstring = multibytecodec_support.load_teststring('iso2022_jp')
    codectests = COMMON_CODEC_TESTS + (
        (b'ab\x1BNdef', 'replace', u'abdef'),
        # a charset can only be designated to the G set (G0, G1 or G2)
        # that RFC 1554 assigns it
        (b'\x1B.A\x1BNi', 'strict', u'\xe9'),
        (b'\x1B$(C\x30\x21\x1B(B', 'strict', u'\uac00'),
        (b'ab\x1B(Adef', 'strict', None),
        (b'ab\x1B(Fdef', 'strict', None),
        (b'ab\x1B.J\x1BNdef', 'strict', None),
        (b'ab\x1B.Bdef', 'strict', None),
        (b'ab\x1B$)Cdef', 'strict', None),
    )

class Test_ISO2022_JP3(multibytecodec_support.TestBase, unittest.TestCase):
    encoding = 'iso2022_jp_3'
    tstring = multibytecodec_support.load_teststring('iso2022_jp')
    codectests = COMMON_CODEC_TESTS + (
        ('ab\x1BNdef', 'replace', u'ab\x1BNdef'),
        ('\x1B$(O\x2E\x23\x1B(B', 'strict', u'\u3402'      ),
        ('\x1B$(O\x2E\x22\x1B(B', 'strict', u'\U0002000B'  ),
        ('\x1B$(O\x24\x77\x1B(B', 'strict', u'\u304B\u309A'),
        ('\x1B$(P\x21\x22\x1B(B', 'strict', u'\u4E02'      ),
        ('\x1B$(P\x7E\x76\x1B(B', 'strict', u'\U0002A6B2'  ),
        (u'\u3402',       'strict', '\x1B$(O\x2E\x23\x1B(B'),
        (u'\U0002000B',   'strict', '\x1B$(O\x2E\x22\x1B(B'),
        (u'\u304B\u309A', 'strict', '\x1B$(O\x24\x77\x1B(B'),
        (u'\u4E02',       'strict', '\x1B$(P\x21\x22\x1B(B'),
        (u'\U0002A6B2',   'strict', '\x1B$(P\x7E\x76\x1B(B'),
        ('ab\x1B$(O\x2E\x21\x1B(Bdef', 'replace', u'ab\uFFFDdef'),
        (u'ab\u4FF1def', 'replace', 'ab?def'),
    )
    xmlcharnametest = (
        u'\xAB\u211C\xBB = \u2329\u1234\u232A',
        '\x1B$(O\x29\x28\x1B(B&real;\x1B$(O\x29\x32\x1B(B = &lang;&#4660;&rang;'
    )

class Test_ISO2022_JP2004(multibytecodec_support.TestBase, unittest.TestCase):
    encoding = 'iso2022_jp_2004'
    tstring = multibytecodec_support.load_teststring('iso2022_jp')
    codectests = COMMON_CODEC_TESTS + (
        ('ab\x1BNdef', 'replace', u'ab\x1BNdef'),
        ('\x1B$(Q\x2E\x23\x1B(B', 'strict', u'\u3402'      ),
        ('\x1B$(Q\x2E\x22\x1B(B', 'strict', u'\U0002000B'  ),
        ('\x1B$(Q\x24\x77\x1B(B', 'strict', u'\u304B\u309A'),
        ('\x1B$(P\x21\x22\x1B(B', 'strict', u'\u4E02'      ),
        ('\x1B$(P\x7E\x76\x1B(B', 'strict', u'\U0002A6B2'  ),
        (u'\u3402',       'strict', '\x1B$(Q\x2E\x23\x1B(B'),
        (u'\U0002000B',   'strict', '\x1B$(Q\x2E\x22\x1B(B'),
        (u'\u304B\u309A', 'strict', '\x1B$(Q\x24\x77\x1B(B'),
        (u'\u4E02',       'strict', '\x1B$(P\x21\x22\x1B(B'),
        (u'\U0002A6B2',   'strict', '\x1B$(P\x7E\x76\x1B(B'),
        ('ab\x1B$(Q\x2E\x21\x1B(Bdef', 'replace', u'ab\u4FF1def'),
        (u'ab\u4FF1def', 'replace', 'ab\x1B$(Q\x2E\x21\x1B(Bdef'),
    )
    xmlcharnametest = (
        u'\xAB\u211C\xBB = \u2329\u1234\u232A',
        '\x1B$(Q\x29\x28\x1B(B&real;\x1B$(Q\x29\x32\x1B(B = &lang;&#4660;&rang;'
    )

class Test_ISO2022_KR(multibytecodec_support.TestBase, unittest.TestCase):
    encoding = 'iso2022_kr'
    tstring = multibytecodec_support.load_teststring('iso2022_kr')
    codectests = COMMON_CODEC_TESTS + (
        (b'ab\x1BNdef', 'replace', u'ab\x1BNdef'),
        # KS X 1001 can only be designated to G1
        (b'\x1B$)C\x0E\x30\x21\x0Fdef', 'strict', u'\uac00def'),
        (b'ab\x1B$(Cdefg', 'strict', None),
        (b'ab\x1B$Cdefg', 'strict', None),
        (b'ab\x1B)Bdefg', 'strict', None),
        (b'ab\x1B$(Cdefg', 'replace', u'ab\ufffddefg'),
    )

    # iso2022_kr.txt cannot be used to test "chunk coding": the escape
    # sequence is only written on the first line
    @unittest.skip('iso2022_kr.txt cannot be used to test "chunk coding"')
    def test_chunkcoding(self):
        pass

def test_main():
    test_support.run_unittest(__name__)

if __name__ == "__main__":
    test_main()
