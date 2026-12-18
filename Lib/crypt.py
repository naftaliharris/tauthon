"""Wrapper to the POSIX crypt library call and associated functionality."""

import sys as _sys

try:
    import _crypt
except ImportError:
    if _sys.platform == 'win32':
        raise ImportError("The crypt module is not supported on Windows")
    else:
        raise ImportError("The required _crypt module was not built as part of Tauthon")

try:
    from thread import allocate_lock as _allocate_lock
except ImportError:
    from dummy_thread import allocate_lock as _allocate_lock

# Python 2 code that calls crypt() with a salt should not pay for what it
# does not use: the methods are probed, and random and collections are
# imported, when mksalt(), methods or a METHOD_* constant is first used.
_lock = _allocate_lock()
_sr = None

# string.ascii_letters + string.digits + './', without importing string
_saltchars = ('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
              '0123456789./')


def mksalt(method=None, *, rounds=None):
    """Generate a salt for the specified method.

    If not specified, the strongest method the C library has will be used,
    or the strongest available one where the C library has only MD5 or DES.

    """
    global _sr
    if method is None:
        _add_methods()
        method = _default
    if rounds is not None and not isinstance(rounds, (int, long)):
        raise TypeError(f'{rounds.__class__.__name__} object cannot be '
                        f'interpreted as an integer')
    if not method.ident:  # traditional
        s = ''
    else:  # modular
        s = f'${method.ident}$'

    if method.ident and method.ident[0] == '2':  # Blowfish variants
        if rounds is None:
            log_rounds = 12
        else:
            log_rounds = (rounds-1).bit_length()
            if rounds != 1 << log_rounds:
                raise ValueError('rounds must be a power of 2')
            if not 4 <= log_rounds <= 31:
                raise ValueError('rounds out of the range 2**4 to 2**31')
        s += f'{log_rounds:02d}$'
    elif method.ident in ('5', '6'):  # SHA-2
        if rounds is not None:
            if not 1000 <= rounds <= 999_999_999:
                raise ValueError('rounds out of the range 1000 to 999_999_999')
            s += f'rounds={rounds}$'
    elif rounds is not None:
        raise ValueError(f"{method} doesn't support the rounds argument")

    if _sr is None:
        from random import SystemRandom
        _sr = SystemRandom()
    s += ''.join(_sr.choice(_saltchars) for char in range(method.salt_chars))
    return s


def crypt(word, salt=None):
    """Return a string representing the one-way hash of a password, with a salt
    prepended.

    If ``salt`` is not specified or is ``None``, the method of mksalt()
    will be selected and a salt generated.  Otherwise,
    ``salt`` may be one of the ``crypt.METHOD_*`` values, or a string as
    returned by ``crypt.mksalt()``.

    """
    # _Method exists once a METHOD_* constant does
    if salt is None or isinstance(salt, globals().get('_Method', ())):
        salt = mksalt(salt)
    return _crypt.crypt(word, salt)


def __getattr__(name):
    if name in ('methods', '_Method', '_default') or name.startswith('METHOD_'):
        _add_methods()
        if name in globals():
            return globals()[name]
    raise AttributeError("'module' object has no attribute %r" % name)


def __dir__():
    _add_methods()
    return sorted(globals())


def _add_methods():
    global _Method
    with _lock:
        if 'methods' in globals():
            return
        import errno
        from collections import namedtuple

        class Method(namedtuple('_Method', 'name ident salt_chars total_size')):

            """Class representing a salt method per the Modular Crypt Format or
            the legacy 2-character crypt method."""

            def __repr__(self):
                return '<crypt.METHOD_{}>'.format(self.name)

        Method.__name__ = '_Method'
        _Method = Method

        #  available salting/crypto methods
        methods = []
        # the ones the C library has itself, not only the copy of libxcrypt
        known = []
        system_knows = getattr(_crypt, '_system_knows', lambda salt: True)

        def _add_method(name, *args, rounds=None, system=False):
            method = _Method(name, *args)
            globals()['METHOD_' + name] = method
            salt = mksalt(method, rounds=rounds)
            if system and not system_knows(salt):
                return False
            result = None
            try:
                result = crypt('', salt)
            except OSError as e:
                # Not all libc libraries support all encryption methods.
                if e.errno in {errno.EINVAL, errno.EPERM, errno.ENOSYS}:
                    return False
                raise
            if result and len(result) == method.total_size:
                methods.append(method)
                if system_knows(salt):
                    known.append(method)
                return True
            return False

        _add_method('SHA512', '6', 16, 106)
        _add_method('SHA256', '5', 16, 63)

        # Choose the strongest supported version of Blowfish hashing.
        # Early versions have flaws.  Version 'a' fixes flaws of
        # the initial implementation, 'b' fixes flaws of 'a'.
        # 'y' is the same as 'b', for compatibility
        # with openwall crypt_blowfish.
        # A version the C library has itself comes first (NetBSD has 'a').
        for system in True, False:
            if any(_add_method('BLOWFISH', '2' + _v, 22, 59 + len(_v),
                               rounds=1<<4, system=system)
                   for _v in ('b', 'y', 'a', '')):
                break

        _add_method('MD5', '1', 8, 34)
        _add_method('CRYPT', None, 2, 13)

        globals()['methods'] = methods
        # New hashes use the strongest method the C library has itself, as
        # in Python 3, so that the system's own tools check them: bcrypt on
        # OpenBSD and NetBSD.  Only where it has just MD5 or DES (macOS)
        # the copy of libxcrypt gives the strongest.
        globals()['_default'] = next(
            (m for m in known if m.name not in ('MD5', 'CRYPT')), methods[0])
