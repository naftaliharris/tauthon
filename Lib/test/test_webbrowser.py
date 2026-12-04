"""webbrowser must not pass a URL to a browser's command line as an option
(CVE-2026-4519, CVE-2026-4786).  The checks come before any browser is
started, so these tests start none."""

import unittest
import webbrowser
from test import test_support

URL = 'http://www.example.com'
CMD_NAME = 'test'


class RejectDashPrefixTest(unittest.TestCase):

    def check_rejected(self, browser_class, url, **kw):
        browser = browser_class(name=CMD_NAME)
        with self.assertRaises(ValueError):
            browser.open(url, **kw)

    def test_generic_browser(self):
        self.check_rejected(webbrowser.GenericBrowser, '--key=val ' + URL)
        self.check_rejected(webbrowser.GenericBrowser, '  -x ' + URL)

    def test_background_browser(self):
        self.check_rejected(webbrowser.BackgroundBrowser, '--key=val ' + URL)

    def test_unix_browser(self):
        for browser_class in (webbrowser.Chrome, webbrowser.Galeon,
                              webbrowser.Mozilla, webbrowser.Opera):
            self.check_rejected(browser_class, '--key=val ' + URL)

    def test_action_substitution(self):
        # gh-148169: "%action" in the URL must not smuggle in an option
        self.check_rejected(webbrowser.Chrome, '%action--incognito')
        # with new=1, Chrome's action is "--new-window", so "%action" alone
        # expands to an option
        self.check_rejected(webbrowser.Chrome, '%action', new=1)

    def test_check_url(self):
        check = webbrowser.BaseBrowser._check_url
        for url in (URL, URL + '/a-b', 'file:///tmp/-x', ''):
            check(url)
        for url in ('-x', ' --x', '\t-x'):
            self.assertRaises(ValueError, check, url)


def test_main():
    test_support.run_unittest(RejectDashPrefixTest)

if __name__ == '__main__':
    test_main()
