#!/usr/bin/env python
"""Put the libffi release below into Modules/_ctypes/libffi.

Takes the release tarball, checks it against the hash below, replaces
Modules/_ctypes/libffi with its contents and applies the patches in
patches/ in order.  Needs the "patch" program.

The patches are libffi fixes that no release has yet; drop the ones a
new release brings.  Those that change Makefile.am or configure.ac also
carry the Makefile.in and configure that the Autoconf and Automake of
the release make from them (2.72 and 1.18.1 for 3.8.3), so for a new
release these parts have to be made again with its versions.

Usage: refresh.py [--download-dir DIR]

With --download-dir, the tarball is taken from (and saved to) DIR
instead of a temporary directory.
"""

from __future__ import print_function

import glob
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

try:
    from urllib.request import urlopen
except ImportError:
    from urllib2 import urlopen

HERE = os.path.dirname(os.path.abspath(__file__))
LIBFFI = os.path.normpath(os.path.join(HERE, os.pardir, os.pardir,
                                       'Modules', '_ctypes', 'libffi'))

VERSION = '3.8.3'
SHA256 = 'ec4eced49619165c5a18a66b00a0a501250e74eb1b0e7b6547c8beabf95a98e2'
URL = ('https://github.com/libffi/libffi/releases/download/v%s/'
       'libffi-%s.tar.gz' % (VERSION, VERSION))


def fetch(download_dir):
    name = os.path.basename(URL)
    filename = os.path.join(download_dir, name)
    if not os.path.exists(filename):
        print('Downloading', name)
        response = urlopen(URL)
        try:
            data = response.read()
        finally:
            response.close()
        with open(filename, 'wb') as f:
            f.write(data)
    with open(filename, 'rb') as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != SHA256:
        sys.exit('%s: SHA-256 is %s, expected %s' % (name, digest, SHA256))
    return filename


def unpack(tarball, work_dir):
    tf = tarfile.open(tarball)
    try:
        if hasattr(tarfile, 'data_filter'):
            tf.extractall(work_dir, filter='data')
        else:
            tf.extractall(work_dir)
    finally:
        tf.close()
    return os.path.join(work_dir, 'libffi-' + VERSION)


def apply_patches(directory):
    for patch in sorted(glob.glob(os.path.join(HERE, 'patches', '*.patch'))):
        print('Applying', os.path.relpath(patch, HERE))
        with open(patch, 'rb') as f:
            subprocess.check_call(['patch', '-p1', '-s', '-F0'],
                                  stdin=f, cwd=directory)
    # GNU patch keeps a .orig copy of a file a hunk had to be moved in.
    for root, dirs, files in os.walk(directory):
        for name in files:
            if name.endswith('.orig'):
                os.remove(os.path.join(root, name))


def main(argv):
    download_dir = None
    if argv[:1] == ['--download-dir'] and len(argv) == 2:
        download_dir = argv[1]
    elif argv:
        sys.exit(__doc__)
    work_dir = tempfile.mkdtemp(prefix='libffi-')
    try:
        if download_dir is None:
            download_dir = os.path.join(work_dir, 'download')
        if not os.path.isdir(download_dir):
            os.makedirs(download_dir)
        source = unpack(fetch(download_dir), work_dir)
        apply_patches(source)
        shutil.rmtree(LIBFFI)
        shutil.copytree(source, LIBFFI)
        print('Wrote', LIBFFI)
    finally:
        shutil.rmtree(work_dir)


if __name__ == '__main__':
    main(sys.argv[1:])
