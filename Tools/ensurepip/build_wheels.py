#!/usr/bin/env python
"""Rebuild the wheels bundled with ensurepip.

Takes the pip and setuptools wheels from PyPI, applies the patches in
patches/pip and patches/setuptools, puts the CA bundle of a newer certifi
into pip's vendored certifi, and writes the wheels, with a new RECORD, to
Lib/ensurepip/_bundled.  The downloads are checked against the hashes
below.  Needs the "patch" program.

Usage: build_wheels.py [--download-dir DIR]

With --download-dir, the wheels are taken from (and saved to) DIR instead
of a temporary directory.
"""

from __future__ import print_function

import base64
import glob
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

try:
    from urllib.request import urlopen
except ImportError:
    from urllib2 import urlopen

HERE = os.path.dirname(os.path.abspath(__file__))
BUNDLED = os.path.join(HERE, os.pardir, os.pardir, 'Lib', 'ensurepip',
                       '_bundled')

PYPI = 'https://files.pythonhosted.org/packages/'

# (file name, URL below PYPI, SHA-256)
PIP = ('pip-20.3.4-py2.py3-none-any.whl',
       '27/79/8a850fe3496446ff0d584327ae44e7500daf6764ca1a382d2d02789accf7/',
       '217ae5161a0e08c0fb873858806e3478c9775caffce5168b50ec885e358c199d')
SETUPTOOLS = (
    'setuptools-44.1.1-py2.py3-none-any.whl',
    'e1/b7/182161210a13158cd3ccc41ee19aadef54496b74f2817cc147006ec932b4/',
    '27a714c09253134e60a6fa68130f78c7037e5562c4f21f8f318f2ae900d152d5')
# Only its cacert.pem is used.
CERTIFI = (
    'certifi-2026.11.20-py3-none-any.whl',
    '6d/39/5eec3296860b94ac20bb8ed807725b88f6adfab3f343df592afd975f5f86/',
    '7422df25243767b9877031a2248cb14d09ddac9beee846f4cef3d5c9191d488f')


def fetch(download_dir, wheel):
    name, path, sha256 = wheel
    filename = os.path.join(download_dir, name)
    if not os.path.exists(filename):
        print('Downloading', name)
        response = urlopen(PYPI + path + name)
        try:
            data = response.read()
        finally:
            response.close()
        with open(filename, 'wb') as f:
            f.write(data)
    with open(filename, 'rb') as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != sha256:
        sys.exit('%s: SHA-256 is %s, expected %s' % (name, digest, sha256))
    return filename


def unpack(wheel, directory):
    with zipfile.ZipFile(wheel) as zf:
        infos = zf.infolist()
        zf.extractall(directory)
    return infos


def apply_patches(directory, project):
    for patch in sorted(glob.glob(os.path.join(HERE, 'patches', project,
                                               '*.patch'))):
        print('Applying', os.path.relpath(patch, HERE))
        with open(patch, 'rb') as f:
            subprocess.check_call(['patch', '-p1', '-s', '-F0',
                                   '--no-backup-if-mismatch'],
                                  stdin=f, cwd=directory)


def record_hash(data):
    digest = hashlib.sha256(data).digest()
    return 'sha256=' + base64.urlsafe_b64encode(digest).decode('ascii') \
        .rstrip('=')


def repack(directory, infos, wheel):
    """Zip directory to wheel, in the order and with the dates and modes
    of the original entries in infos; new files come last.
    """
    names = [info.filename for info in infos]
    record = [name for name in names
              if name.endswith('.dist-info/RECORD')][0]
    files = []
    for root, dirs, filenames in os.walk(directory):
        dirs.sort()
        for filename in sorted(filenames):
            path = os.path.join(root, filename)
            files.append(os.path.relpath(path, directory)
                         .replace(os.sep, '/'))
    order = dict((name, i) for i, name in enumerate(names))
    files.sort(key=lambda name: (order.get(name, len(order)), name))
    original = dict((info.filename, info) for info in infos)
    newest = max(info.date_time for info in infos)

    lines = []
    for name in files:
        if name == record:
            continue
        with open(os.path.join(directory, name), 'rb') as f:
            data = f.read()
        lines.append('%s,%s,%d' % (name, record_hash(data), len(data)))
    lines.append(record + ',,')
    with open(os.path.join(directory, record), 'wb') as f:
        f.write(('\n'.join(lines) + '\n').encode('utf-8'))

    with zipfile.ZipFile(wheel, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name in files:
            info = zipfile.ZipInfo(name)
            old = original.get(name)
            info.date_time = old.date_time if old else newest
            info.external_attr = old.external_attr if old else 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(os.path.join(directory, name), 'rb') as f:
                zf.writestr(info, f.read())


def build(download_dir, work_dir, wheel, project, certifi=None):
    directory = os.path.join(work_dir, project)
    infos = unpack(fetch(download_dir, wheel), directory)
    apply_patches(directory, project)
    if certifi is not None:
        with zipfile.ZipFile(certifi) as zf:
            data = zf.read('certifi/cacert.pem')
        with open(os.path.join(directory, 'pip', '_vendor', 'certifi',
                               'cacert.pem'), 'wb') as f:
            f.write(data)
    target = os.path.join(BUNDLED, wheel[0])
    repack(directory, infos, target)
    print('Wrote', os.path.normpath(target))


def main(argv):
    download_dir = None
    if argv[:1] == ['--download-dir'] and len(argv) == 2:
        download_dir = argv[1]
    elif argv:
        sys.exit(__doc__)
    work_dir = tempfile.mkdtemp(prefix='ensurepip-wheels-')
    try:
        if download_dir is None:
            download_dir = os.path.join(work_dir, 'download')
        if not os.path.isdir(download_dir):
            os.makedirs(download_dir)
        for old in glob.glob(os.path.join(BUNDLED, '*.whl')):
            os.remove(old)
        build(download_dir, work_dir, SETUPTOOLS, 'setuptools')
        build(download_dir, work_dir, PIP, 'pip',
              certifi=fetch(download_dir, CERTIFI))
    finally:
        shutil.rmtree(work_dir)


if __name__ == '__main__':
    main(sys.argv[1:])
