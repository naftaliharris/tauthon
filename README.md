Tauthon
=======

[![CI](https://github.com/naftaliharris/tauthon/actions/workflows/ci.yml/badge.svg)](https://github.com/naftaliharris/tauthon/actions/workflows/ci.yml)

Tauthon is a backwards-compatible fork of the Python 2.7.18 interpreter with new
syntax, builtins, and libraries backported from Python 3.x. Python code and
C-extensions targeting Python 2.7 or below are expected to run unmodified on
Tauthon and produce the same output. [But with Tauthon, that code can now use
some of the new features from Python
3.x.](https://www.naftaliharris.com/blog/why-making-python-2.8/)

Tauthon runs code written for Python 2.7 as Python 2.7.18, and tells it so,
as PyPy does: `sys.version_info`, `sys.version`, `platform.python_version()`
and, for extension modules, `Py_GetVersion()` and `PY_VERSION` give 2.7.18. So
every version check written for Python 2.7 accepts Tauthon. Tauthon's own
version is `sys.implementation.version` (`sys.implementation.name` is
`'tauthon'`), C code has it as `TAUTHON_VERSION_HEX`, and `sys.version`, the
interactive banner and `tauthon -VV` show it after the language version:

```
Python 2.7.18 (default, Dec 12 2026, 12:00:00)
[Tauthon 2.8.5 with GCC 14.2.0] on linux2
```

Tauthon's installation is still named by Tauthon's version: `lib/tauthon2.8`,
`tauthon2.8-config`, `libtauthon2.8.so`.

Virtual environments: Tauthon has the `venv` module (see below), and
[virtualenv-tauthon](https://github.com/stefantalpalaru/virtualenv-tauthon)
adds Tauthon to virtualenv.

What's new in Tauthon
-------------------------

* ### Function Annotations

    ```python
    >>> def f(a:int, b:str) -> list:
    ...     pass
    ...
    >>> f.__annotations__
    {'a': <type 'int'>, 'b': <type 'str'>, 'return': <type 'list'>}
    ```

    *More info: [PEP 3107](https://www.python.org/dev/peps/pep-3107/)*


* ### Keyword-Only Arguments

    ```python
    >>> def f(a, *, b):
    ...     pass
    ...
    >>> f(1, 2)
    Traceback (most recent call last):
      File "<stdin>", line 1, in <module>
    TypeError: f() takes exactly 1 positional argument (2 given)
    >>> f(1, b=2)
    >>>
    ```

    As in Python 3.6, a trailing comma may also follow `*args`, keyword-only
    arguments and `**kwargs`, in `def` and in `lambda`:

    ```python
    >>> def g(
    ...     a,
    ...     *args,
    ...     b=1,
    ...     **kwargs,
    ... ):
    ...     return a, args, b, kwargs
    ...
    >>> g(1, 2, b=3, c=4)
    (1, (2,), 3, {'c': 4})
    ```

    *More info: [PEP 3102](https://www.python.org/dev/peps/pep-3102/)*


* ### "async" and "await" Syntax

    ```python
    >>> import types
    >>> @types.coroutine
    ... def delayed_print():
    ...     printme = yield
    ...     print printme
    ...
    >>> async def main():
    ...     while True:
    ...         await delayed_print()
    ...
    >>> coro = main()
    >>> coro.send(None)
    >>> coro.send("hello")
    hello
    >>> coro.send("there")
    there
    >>> coro.send("friend")
    friend
    ```

    *More info: [PEP 492](https://www.python.org/dev/peps/pep-0492/),
                [Tutorial](http://www.snarky.ca/how-the-heck-does-async-await-work-in-python-3-5)*


* ### Asynchronous Generators and Comprehensions

    ```python
    >>> async def ticker(n):
    ...     for i in range(n):
    ...         yield i
    ...
    >>> async def main():
    ...     return [i * 10 async for i in ticker(3)]
    ...
    >>> coro = main()
    >>> try:
    ...     coro.send(None)
    ... except StopIteration as e:
    ...     print e.value
    ...
    [0, 10, 20]
    ```

    *More info: [PEP 525](https://www.python.org/dev/peps/pep-0525/),
                [PEP 530](https://www.python.org/dev/peps/pep-0530/)*


* ### Argument-less "super"

    ```python
    >>> class MyList(list):
    ...     def __repr__(self):
    ...             return "MyList" + super().__repr__()
    ...
    >>> MyList(range(3))
    MyList[0, 1, 2]
    ```

    *More info: [PEP 3135](https://www.python.org/dev/peps/pep-3135/),
                [API Docs](https://docs.python.org/3/library/functions.html#super)*


* ### New Metaclass Syntax

    ```python
    >>> from collections import OrderedDict
    >>> class Meta(type):
    ...     @staticmethod
    ...     def __prepare__(name, bases, **kwds):
    ...             return OrderedDict()
    ...     def __new__(cls, name, bases, namespace, **kwds):
    ...             namespace.update(kwds)
    ...             res = type.__new__(cls, name, bases, dict(namespace))
    ...             res._namespace = namespace
    ...             return res
    ...     def __init__(*args, **kwds):
    ...             pass
    ...
    >>> class MyClass(metaclass=Meta, foo="bar"):
    ...     def first(self): pass
    ...     def second(self): pass
    ...     def third(self): pass
    ...
    >>> MyClass.foo
    'bar'
    >>> MyClass._namespace
    OrderedDict([('__module__', '__main__'), ('first', <function first at 0x1007ef568>), ('second', <function second at 0x10131b060>), ('third', <function third at 0x10131b118>), ('foo', 'bar')])
    ```

    `__prepare__` is called for class statements with `metaclass=` or another
    keyword, and for the subclasses of such classes. Class statements of
    Python 2, also with `__metaclass__`, build their class in a plain dict
    and pick their metaclass as Python 2.7 does.

    *More info: [PEP 3115](https://www.python.org/dev/peps/pep-3115/),
                [Introduction to Metaclasses (in Python 2.x)](http://stackoverflow.com/a/6581949),
                [API Docs (Python 3.x)](https://docs.python.org/3/reference/datamodel.html#metaclasses)*


* ### "nonlocal"

    ```python
    >>> x = 0
    >>> def f():
    ...     x = 1
    ...     def g():
    ...         nonlocal x
    ...         x = 2
    ...     print x
    ...     g()
    ...     print x
    ...
    >>> print x; f(); print x
    0
    1
    2
    0
    >>> nonlocal = True; print nonlocal
    True
    ```

    Caveat: As you can see, to maintain backwards compatibility nonlocal is not
    a keyword, unlike in Python 3.x. So it can still be used as an identifier.

    *More info: [PEP 3104](https://www.python.org/dev/peps/pep-3104/),
                [API Docs](https://docs.python.org/3/reference/simple_stmts.html#nonlocal)*


* ### "yield from" Syntax

    ```python
    >>> def generator():
    ...     yield from range(3)
    ...     yield from ['a', 'b', 'c']
    ...
    >>> [x for x in generator()]
    [0, 1, 2, 'a', 'b', 'c']
    ```

    *More info: [PEP 380](https://www.python.org/dev/peps/pep-0380/)*


* ### Extended Iterable Unpacking

    ```python
    >>> first, *rest = range(4)
    >>> first, rest
    (0, [1, 2, 3])
    >>> for a, *b, c in [(1, 2, 3, 4), (5, 6)]:
    ...     print a, b, c
    ...
    1 [2, 3] 4
    5 [] 6
    ```

    *More info: [PEP 3132](https://www.python.org/dev/peps/pep-3132/)*


* ### Additional Unpacking Generalizations

    ```python
    >>> def f(*args, **kwargs):
    ...     return args, kwargs
    ...
    >>> f(*[1, 2], *(3,), 4, **{'a': 5}, b=6)
    ((1, 2, 3, 4), {'a': 5, 'b': 6})
    >>> [*range(3), *'ab']
    [0, 1, 2, 'a', 'b']
    >>> {**{'a': 1}, 'b': 2}
    {'a': 1, 'b': 2}
    ```

    *More info: [PEP 448](https://www.python.org/dev/peps/pep-0448/)*


* ### "raise ... from ..." Syntax

    ```python
    >>> class ConfigError(Exception): pass
    ...
    >>> def load(config):
    ...     try:
    ...         return config['path']
    ...     except KeyError as e:
    ...         raise ConfigError('no path in the configuration') from e
    ...
    >>> try:
    ...     load({})
    ... except ConfigError as e:
    ...     print repr(e.__cause__)
    ...
    KeyError('path',)
    >>> load({})
    Traceback (most recent call last):
      File "<stdin>", line 3, in load
    KeyError: 'path'

    The above exception was the direct cause of the following exception:

    Traceback (most recent call last):
      File "<stdin>", line 1, in <module>
      File "<stdin>", line 5, in load
    __main__.ConfigError: no path in the configuration
    ```

    `raise ... from None` leaves the cause out. Classic exception classes of
    Python 2 can be raised and given as the cause, too. The exception gets
    `__cause__` and `__suppress_context__` in its `__dict__`, and its cause
    `__traceback__`, as `future.utils.raise_from` sets them on Python 2.
    Caveat: Exceptions are not chained implicitly (`__context__`), and only
    exceptions raised this way get these attributes, so that code for Python
    2.7 that sets them itself keeps working as before.

    `with_traceback()` of Python 3 gives an exception the traceback to go on
    from when it is raised:

    ```python
    >>> import sys
    >>> try:
    ...     {}['config']
    ... except KeyError:
    ...     tb = sys.exc_info()[2]
    ...
    >>> e = RuntimeError('no configuration').with_traceback(tb)
    >>> e.__traceback__ is tb
    True
    ```

    *More info: [PEP 3134](https://www.python.org/dev/peps/pep-3134/),
                [PEP 415](https://www.python.org/dev/peps/pep-0415/)*


* ### "typing" Module

    ```python
    >>> from typing import List, Dict
    >>> List[Dict[str, int]]
    typing.List[typing.Dict[str, int]]
    >>> def wordcount(words:List[str]) -> Dict[str, int]:
    ...     return collections.Counter(words)
    ...
    >>> from typing import get_type_hints
    >>> get_type_hints(wordcount) == {'words': List[str], 'return': Dict[str, int]}
    True
    ```

    The module is that of the typing 3.10.0.0 backport for Python 2 (with
    Protocol, Literal, TypedDict, Final and the like), with `get_type_hints()`
    and the types of coroutines and asynchronous iterators of Python 3.

    *More info: [PEP 483](https://www.python.org/dev/peps/pep-0483/),
                [PEP 484](https://www.python.org/dev/peps/pep-0484/),
                [API Docs](https://docs.python.org/3/library/typing.html)*


* ### Function Signatures in "inspect"

    ```python
    >>> import inspect
    >>> def f(a:int, b, *args, c:str="foo", **kwds) -> list: pass
    ...
    >>> inspect.signature(f)
    <Signature (a:int, b, *args, c:str='foo', **kwds) -> list>
    >>> inspect.signature(f).parameters['c'].default
    'foo'
    ```

    `inspect.getfullargspec()` gives a `FullArgSpec`, which also has the
    attribute `keywords` of Python 2's `ArgSpec`.

    *More info: [PEP 362](https://www.python.org/dev/peps/pep-0362/),
                [API Docs](https://docs.python.org/3/library/inspect.html#introspecting-callables-with-the-signature-object)*


* ### Matrix Multiplication Operator

    ```python
    >>> import numpy as np
    >>> class Matrix(np.matrix):
    ...     def __matmul__(self, other):
    ...         return np.dot(self, other)
    ...
    >>> X = Matrix([[1, 2], [3, 4]])
    >>> Y = Matrix([[4, 3], [2, 1]])
    >>> print X
    [[1 2]
     [3 4]]
    >>> print Y
    [[4 3]
     [2 1]]
    >>> print X @ Y
    [[ 8  5]
     [20 13]]
    >>> X @= Y
    >>> X
    matrix([[ 8,  5],
            [20, 13]])
    ```

    *More info: [PEP 465](https://www.python.org/dev/peps/pep-0465/)*


* ### Fine-grained OSErrors

    ```python
    >>> open("not a file")
    Traceback (most recent call last):
      File "<stdin>", line 1, in <module>
    IOError: [Errno 2] No such file or directory: 'not a file'
    >>> try:
    ...     open("not a file")
    ... except FileNotFoundError:
    ...     pass
    ...
    >>>
    ```

    Caveat: As you can see from the example, to maintain full backwards
    compatibility Tauthon does not raise these new OSErrors. Rather it gives
    you fine-grained OSErrors that you can catch, as an alternative to
    checking errno.

    *More info: [PEP 3151](https://www.python.org/dev/peps/pep-3151/),
                [API Docs](https://docs.python.org/3/library/exceptions.html#os-exceptions)*


* ### Underscores in Numeric Literals

    ```python
    >>> 1_234_567
    1234567
    >>> 0xBEEF_CAFE
    3203386110
    >>> 0b1111_0000
    240
    >>>
    ```

    *More info: [PEP 515](https://www.python.org/dev/peps/pep-0515/)*


* ### Module "__getattr__" and "__dir__"

    ```python
    >>> import types
    >>> config = types.ModuleType('config')
    >>> config.timeout = 30
    >>> def __getattr__(name):
    ...     if name == 'TIMEOUT':  # the old name
    ...         return config.timeout
    ...     raise AttributeError(name)
    ...
    >>> config.__getattr__ = __getattr__
    >>> config.TIMEOUT
    30
    ```

    A module can define `__getattr__` for the names it does not have, for
    example for old names or for values that are expensive to create, and
    `__dir__` for what `dir()` shows.

    *More info: [PEP 562](https://www.python.org/dev/peps/pep-0562/)*


* ### Formatted String Literals

    ```python
    >>> name = 'Tauthon'
    >>> f'Hello {name}!'
    'Hello Tauthon!'
    >>> value = 3.14159
    >>> f'{value:8.3f}|{name!r:>10}'
    "   3.142| 'Tauthon'"
    >>> f'{name=}, {len(name) * 2 = }'
    "name='Tauthon', len(name) * 2 = 14"
    >>> type(f'{name}'), type(f'{u"text"}')
    (<type 'str'>, <type 'unicode'>)
    ```

    An f-string is a `str`, or a `unicode` string when one of its parts is
    one, as with `unicode_literals`. The `=` form is that of Python 3.8.

    *More info: [PEP 498](https://www.python.org/dev/peps/pep-0498/)*


* ### Variable Annotations

    ```python
    >>> from typing import Dict, List
    >>> primes: List[int] = []
    >>> class Starship:
    ...     stats: Dict[str, int] = {}
    ...     captain: str
    ...
    >>> Starship.__annotations__
    OrderedDict([('stats', typing.Dict[str, int]), ('captain', <type 'str'>)])
    ```

    Variables and attributes can be annotated like function arguments. In
    a module or class the annotations of simple names are stored in
    `__annotations__`, an ordered mapping, as PEP 526 asks. In a function
    they are not evaluated.

    *More info: [PEP 526](https://www.python.org/dev/peps/pep-0526/)*


* ### Postponed Evaluation of Annotations

    ```python
    >>> from __future__ import annotations
    >>> from typing import Optional, get_type_hints
    >>> class Node:
    ...     parent: Optional[Node] = None
    ...     def add(self, child: Node) -> Node:
    ...         pass
    ...
    >>> Node.add.__annotations__
    {'return': 'Node', 'child': 'Node'}
    >>> get_type_hints(Node.add)['child'] is Node
    True
    ```

    With `from __future__ import annotations`, annotations are stored as
    strings and not evaluated, so they can name a class before it is
    defined. The strings are evaluated without the future features of the
    module, so a unicode string keeps its `u` prefix.

    *More info: [PEP 563](https://www.python.org/dev/peps/pep-0563/)*


* ### "dataclasses" Module

    ```python
    >>> from dataclasses import dataclass
    >>> @dataclass
    ... class InventoryItem:
    ...     name: str
    ...     unit_price: float
    ...     quantity_on_hand: int = 0
    ...
    >>> InventoryItem('widget', 3.0)
    InventoryItem(name='widget', unit_price=3.0, quantity_on_hand=0)
    ```

    The `dataclass` decorator adds `__init__`, `__repr__`, `__eq__` and
    other methods to a class from its variable annotations. The module is
    the one of Python 3.13, adapted to Python 2.

    *More info: [PEP 557](https://www.python.org/dev/peps/pep-0557/),
                [API Docs](https://docs.python.org/3/library/dataclasses.html)*


* ### "concurrent.futures" Module

    ```python
    >>> from concurrent.futures import ThreadPoolExecutor
    >>> from datetime import datetime
    >>> import time
    >>> def snooze(seconds):
    ...     print "It's now %s, snoozing for %d seconds." % (datetime.now(), seconds)
    ...     time.sleep(seconds)
    ...     print "BEEP BEEP BEEP it's %s, time to get up!" % datetime.now()
    ...
    >>> def snooze_again(future):
    ...     print "Going back to sleep"
    ...     snooze(3)
    ...
    >>> pool = ThreadPoolExecutor()
    >>> future = pool.submit(snooze, 60)
    It's now 2016-11-17 12:09:41.822658, snoozing for 60 seconds.
    >>> print future
    <Future at 0x1040b7b10 state=running>
    >>> future.add_done_callback(snooze_again)
    >>> print datetime.now()
    2016-11-17 12:10:11.189143
    >>> BEEP BEEP BEEP it's 2016-11-17 12:10:41.824054, time to get up!
    Going back to sleep
    It's now 2016-11-17 12:10:41.824206, snoozing for 3 seconds.
    BEEP BEEP BEEP it's 2016-11-17 12:10:44.829196, time to get up!
    ```

    As in the [futures](https://pypi.org/project/futures/) backport for
    Python 2, a future of `ThreadPoolExecutor` keeps the traceback of the
    exception of its call: `result()` raises it with that traceback, and
    `exception_info()` returns both. `set_exception_info()` sets both.

    *More info: [PEP 3148](https://www.python.org/dev/peps/pep-3148/),
                [API Docs](https://docs.python.org/3/library/concurrent.futures.html)*


* ### "types.MappingProxyType"

    ```python
    >>> import types
    >>> original = {'a': 1}
    >>> read_only_view = types.MappingProxyType(original)
    >>> read_only_view['a']
    1
    >>> read_only_view['b'] = 2
    Traceback (most recent call last):
      File "<stdin>", line 1, in <module>
    TypeError: 'dict_proxy' object does not support item assignment
    >>> original['c'] = 3
    >>> original
    {'a': 1, 'c': 3}
    >>> read_only_view['c']
    3
    ```

    *More info: [API Docs](https://docs.python.org/3.5/library/types.html#types.MappingProxyType)*


* ### "selectors" Module

    ```python
    >>> import selectors, socket
    >>> sel = selectors.DefaultSelector()
    >>> def on_read(conn):
    ...     print 'got', conn.recv(100)
    ...
    >>> a, b = socket.socketpair()
    >>> key = sel.register(a, selectors.EVENT_READ, on_read)
    >>> b.sendall(b'hello')
    >>> for key, events in sel.select(timeout=1):
    ...     key.data(key.fileobj)
    ...
    got hello
    ```

    *More info: [API Docs](https://docs.python.org/3/library/selectors.html)*

* ### "subprocess.run()" and Timeouts

    ```python
    >>> import subprocess
    >>> subprocess.run(['echo', 'hello'], capture_output=True)
    CompletedProcess(args=['echo', 'hello'], returncode=0, stdout='hello\n', stderr='')
    >>> subprocess.run('sleep 5', shell=True, timeout=0.1)
    Traceback (most recent call last):
      ...
    TimeoutExpired: Command 'sleep 5' timed out after 0.1 seconds
    ```

    *More info: [API Docs](https://docs.python.org/3/library/subprocess.html)*

* ### SHA-3 and SHAKE in "hashlib"

    ```python
    >>> import hashlib
    >>> hashlib.sha3_256(b'abc').hexdigest()[:16]
    '3a985da74fe225b2'
    >>> hashlib.shake_128(b'abc').hexdigest(8)
    '5881092dd818bf5c'
    ```

    *More info: [API Docs](https://docs.python.org/3/library/hashlib.html#sha-3-and-shake)*

* ### Hashing methods in "crypt"

    ```python
    >>> import crypt
    >>> crypt.methods[0]
    <crypt.METHOD_SHA512>
    >>> hashed = crypt.crypt('secret', crypt.mksalt(crypt.METHOD_SHA512))
    >>> crypt.crypt('secret', hashed) == hashed
    True
    ```

    *More info: [API Docs](https://docs.python.org/3.12/library/crypt.html)*

* ### "venv" Module

    ```
    $ tauthon -m venv env
    $ . env/bin/activate
    (env) $ pip install six
    (env) $ python -c 'import six'
    ```

    *More info: [PEP 405](https://www.python.org/dev/peps/pep-0405/),
                [API Docs](https://docs.python.org/3/library/venv.html)*

* ### Extraction Filters in "tarfile"

    ```python
    >>> import tarfile
    >>> with tarfile.open('download.tar.gz') as tar:
    ...     tar.extractall('dest', filter='data')
    ...
    >>> tarfile.open('evil.tar').extractall('dest', filter='data')
    Traceback (most recent call last):
      ...
    tarfile.OutsideDestinationError: '../evil.sh' would be extracted to '/home/me/evil.sh', which is outside the destination
    ```

    Caveat: Without `filter`, archives are extracted as in Python 2.7.

    *More info: [PEP 706](https://www.python.org/dev/peps/pep-0706/),
                [API Docs](https://docs.python.org/3/library/tarfile.html#tarfile-extraction-filter)*

* ### "CodeType.replace()"

    ```python
    >>> def make_getter(name):
    ...     def getter(obj):
    ...         return obj[name]
    ...     getter.__code__ = getter.__code__.replace(co_name='get_' + name)
    ...     return getter
    ...
    >>> get_id = make_getter('id')
    >>> get_id({})
    Traceback (most recent call last):
      File "<stdin>", line 1, in <module>
      File "<stdin>", line 3, in get_id
    KeyError: 'id'
    ```

    `types.CodeType()` also takes its arguments in the order of Python 3.0
    to 3.7, with `kwonlyargcount` second.

    *More info: [API Docs](https://docs.python.org/3/library/types.html#types.CodeType.replace)*

* ### Python 3 Names in "unittest"

    ```python
    >>> import unittest
    >>> class Test(unittest.TestCase):
    ...     def runTest(self): pass
    ...
    >>> t = Test()
    >>> t.assertCountEqual([1, 2, 2], [2, 1, 2])
    >>> with t.assertRaisesRegex(ValueError, 'invalid literal'):
    ...     int('x')
    ...
    >>> t.assertRegex('Tauthon', r'\d')
    Traceback (most recent call last):
      ...
    AssertionError: Regexp didn't match: '\\d' not found in 'Tauthon'
    ```

    *More info: [API Docs](https://docs.python.org/3/library/unittest.html#unittest.TestCase.assertCountEqual)*

* ### "__next__" and "__bool__"

    ```python
    >>> class Countdown:
    ...     def __init__(self, n):
    ...         self.n = n
    ...     def __iter__(self):
    ...         return self
    ...     def __next__(self):
    ...         if self.n == 0:
    ...             raise StopIteration
    ...         self.n -= 1
    ...         return self.n
    ...     def __bool__(self):
    ...         return self.n > 0
    ...
    >>> list(Countdown(3))
    [2, 1, 0]
    >>> bool(Countdown(0))
    False
    ```

    Classes can define the iterator and truth methods under the names of
    Python 3. A class that defines both names uses the one of Python 2.

* ### UTF-8 as the default source encoding

    ```
    $ cat greet.py
    print "Grüße", len(u"Grüße")
    $ tauthon greet.py
    Grüße 5
    ```

    *More info: [PEP 3120](https://www.python.org/dev/peps/pep-3120/)*

* ### monotonic time, performance counter, and process time functions

    ```python
    >>> import time
    >>> start = time.perf_counter()
    >>> time.sleep(0.25)
    >>> print 'took %.2f s' % (time.perf_counter() - start)
    took 0.25 s
    >>> deadline = time.monotonic() + 5   # unaffected by changes of the system clock
    >>> cpu = time.process_time()         # CPU time of this process
    ```

    *More info: [PEP 418](https://www.python.org/dev/peps/pep-0418/)*

* ### tab completion enabled by default in the interactive interpreter

    ```python
    >>> import os
    >>> os.pa<Tab><Tab>
    os.pardir           os.path             os.pathconf(        os.pathconf_names   os.pathsep
    ```


    *More info: [BPO 5845](https://bugs.python.org/issue5845)*

* ### "readline.backend"

    ```python
    >>> import readline
    >>> readline.backend
    'readline'
    ```

    With libedit, as on macOS and the BSDs, it is `'editline'`, and
    `parse_and_bind()` takes the lines of GNU readline there, too.

    *More info: [API Docs](https://docs.python.org/3/library/readline.html#readline.backend)*

* ### "version" in "random.seed()"

    ```python
    >>> import random
    >>> random.seed('the quick brown fox', version=2)
    >>> random.random()
    0.13389943525745795
    >>> random.seed('the quick brown fox', version=1)
    >>> random.random()
    0.7493883695700719
    ```

    With `version=2` all bits of a `str`, `unicode` or `bytearray` seed
    are used, as in Python 3. `version=1` gives the same numbers as Python 2
    on 64-bit Unix, whatever the system and even with `-R`. Without
    `version`, seeding works as in Python 2.

    *More info: [API Docs](https://docs.python.org/3/library/random.html#random.seed)*

* ### Compiled Python 2.7 code

    Tauthon runs the `.pyc` files of Python 2.7 as they are, with or without
    their source, also from zip files: the bytecode of Python 2.7 is a
    subset of Tauthon's. Tauthon writes `.pyc` files of its own.

* ### Flexible String Representation

    Unicode strings take 1, 2 or 4 bytes per character, as many as their
    widest character needs, and every build handles all of Unicode:

    ```python
    >>> import sys
    >>> sys.getsizeof(u'a' * 100), sys.getsizeof(u'\u20ac' * 100)
    (149, 250)
    >>> len(u'\U0001f600'), sys.maxunicode
    (1, 1114111)
    ```

    Python 2.7 needs 250 bytes (UCS2 builds) or 452 bytes (UCS4 builds) for
    `u'a' * 100`. On UCS2 builds, a character above U+FFFF is one character
    now, not a surrogate pair. Extension modules compiled for Python 2.7 keep
    working without being rebuilt: Tauthon recognizes them and gives
    strings the representation they expect.

    *More info: [PEP 393](https://www.python.org/dev/peps/pep-0393/)*

* ### "surrogatepass" Error Handler

    ```python
    >>> pair = u'\ud83d\ude00'
    >>> len(pair)
    2
    >>> pair.encode('utf-8', 'surrogatepass')
    '\xed\xa0\xbd\xed\xb8\x80'
    >>> len(pair.encode('utf-8'))
    4
    ```

    This is the error handler from Python 3. With UTF-8 it keeps a
    surrogate pair as two code points, while the codec of Python 2 joins
    it into one character. marshal and pickle use it, so a surrogate pair
    in the source stays one in `.pyc` files and pickles.

    *More info: [API Docs](https://docs.python.org/3/library/codecs.html#error-handlers)*

* ### module/function aliases and wrappers matching Python3's module renaming and reorganization

    ```python
    >>> from urllib.parse import urlencode
    >>> from html.parser import HTMLParser
    >>> from http.client import HTTPSConnection, NOT_FOUND
    >>> from collections.abc import Mapping
    >>> from itertools import zip_longest
    ```

    The modules offer everything the Python 2 modules do, as the future
    package does under these names on Python 2.7, so code for Python 2 that
    uses future runs unchanged.

    *More info: [PR #128](https://github.com/naftaliharris/tauthon/pull/128)*

Building and Installation
-------------------------

Linux:

```
$ ./configure
$ make
```

OSX:

```
$ brew install openssl xz
$ CPPFLAGS="-I$(brew --prefix openssl)/include" LDFLAGS="-L$(brew --prefix openssl)/lib" MACOSX_DEPLOYMENT_TARGET=10.6 ./configure
$ make
```

You can then run Tauthon with `./tauthon` or `./tauthon.exe`.

Install with
```
$ make install
```


Backwards-incompatibilities
---------------------------

There are a small handful of backwards incompatibilities introduced by
Tauthon. Triggering these involves checking the Python version, introspection of
Python internals (including the AST), or depending on errors being raised from
nonexistent new features.


License
-------

Tauthon is licensed under the Python Software License, (see the LICENSE file
for details). This is not an official Python release; see [PEP
404](https://www.python.org/dev/peps/pep-0404/).
