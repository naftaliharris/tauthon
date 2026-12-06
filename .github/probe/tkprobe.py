# Diagnostic only (branch ci/macos-tk-probe, not for a PR): run every Tk
# GUI test on its own with a time limit and report hangs and failures as
# GitHub annotations, which can be read without logging in.
import os, subprocess, sys, unittest

here = os.path.dirname(os.path.abspath(__file__))
top = os.path.abspath(os.path.join(here, os.pardir, os.pardir))
sys.path.insert(0, os.environ.get('TKTESTS') or os.path.join(top, 'Lib', 'lib-tk', 'test'))
from test import test_support
test_support.use_resources = ['gui']

def ids(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            for i in ids(t):
                yield i
        else:
            yield t.id()

if sys.argv[1] == '--one':
    suite = unittest.defaultTestLoader.loadTestsFromName(sys.argv[2])
    r = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    sys.exit(0 if r.wasSuccessful() else 1)

import runtktests
names = []
for pkg in sys.argv[1:]:
    for mod in runtktests.get_tests_modules(packages=[pkg]):
        names.extend(ids(unittest.defaultTestLoader.loadTestsFromModule(mod)))
print('%d tests' % len(names))
hung, failed = [], []
for name in names:
    p = subprocess.Popen(['perl', '-e', 'alarm shift; exec @ARGV', '60',
                          sys.executable, '-u', __file__, '--one', name],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.communicate()[0]
    if p.returncode == 0:
        continue
    tail = out.strip().splitlines()[-25:]
    print('%s rc=%s\n  %s' % (name, p.returncode, '\n  '.join(tail)))
    (hung if p.returncode in (-14, 142) else failed).append((name, tail))
    if len(hung) >= 5 and all(n in dict(hung) for n in names[names.index(name) - 4:names.index(name) + 1]):
        print('five hangs in a row, stopping')
        break

def note(kind, title, items):
    if not items:
        return
    msg = '\n'.join('%s\n    %s' % (n, '\n    '.join(t[-12:])) for n, t in items)
    msg = msg[:60000].replace('%', '%25').replace('\r', '').replace('\n', '%0A')
    print('::%s title=%s::%s' % (kind, title, msg))

tag = os.environ.get('TAG', '')
note('error', 'hung (60 s) %s' % tag, hung)
note('warning', 'failed %s' % tag, failed)
print('::notice title=summary %s::%d tests, %d hung, %d failed'
      % (tag, len(names), len(hung), len(failed)))
