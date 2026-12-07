"""The modules under the names of Python 3 offer what the Python 2 modules
offer, as the future package for Python 2 does under these names: Tauthon's
modules hide those of future, so code for Python 2 that uses future relies
on them."""

import unittest
from test import test_support


class ModuleNamesTest(unittest.TestCase):

    def check(self, new, old, extra=()):
        new = __import__(new, fromlist=['*'])
        old = __import__(old, fromlist=['*'])
        for name in list(getattr(old, '__all__', [])) + list(extra):
            self.assertIs(getattr(new, name), getattr(old, name),
                          '%s.%s' % (new.__name__, name))

    def test_http_client(self):
        import httplib
        constants = [n for n in dir(httplib) if n.isupper() and
                     not n.startswith('_') and
                     isinstance(getattr(httplib, n), int)]
        self.assertIn('NOT_FOUND', constants)
        self.check('http.client', 'httplib', ['HTTPMessage'] + constants)
        import http.client
        for name in http.client.__all__:
            getattr(http.client, name)

    def test_http_cookies(self):
        self.check('http.cookies', 'Cookie', ['Morsel'])

    def test_http_server(self):
        for old in 'BaseHTTPServer', 'CGIHTTPServer', 'SimpleHTTPServer':
            self.check('http.server', old)
        self.check('http.server', 'CGIHTTPServer', ['_url_collapse_path'])

    def test_http_cookiejar(self):
        self.check('http.cookiejar', 'cookielib')

    def test_html(self):
        self.check('html.parser', 'HTMLParser', ['HTMLParseError'])
        self.check('html.entities', 'htmlentitydefs')

    def test_copyreg(self):
        self.check('copyreg', 'copy_reg')


def test_main():
    test_support.run_unittest(ModuleNamesTest)

if __name__ == '__main__':
    test_main()
