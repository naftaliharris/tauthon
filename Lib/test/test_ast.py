import sys, itertools, unittest
from test import test_support
import ast

def to_tuple(t):
    if t is None or isinstance(t, (basestring, int, long, complex)):
        return t
    elif isinstance(t, list):
        return [to_tuple(e) for e in t]
    result = [t.__class__.__name__]
    if hasattr(t, 'lineno') and hasattr(t, 'col_offset'):
        result.append((t.lineno, t.col_offset))
    if t._fields is None:
        return tuple(result)
    for f in t._fields:
        result.append(to_tuple(getattr(t, f)))
    return tuple(result)


# These tests are compiled through "exec"
# There should be at least one test per statement
exec_tests = [
    # None
    "None",
    # FunctionDef
    "def f(): pass",
    # FunctionDef with arg
    "def f(a): pass",
    # FunctionDef with arg and default value
    "def f(a=0): pass",
    # FunctionDef with varargs
    "def f(*args): pass",
    # FunctionDef with kwargs
    "def f(**kwargs): pass",
    # FunctionDef with all kind of args
    "def f(a, b=1, c=None, d=[], e={}, *args, **kwargs): pass",
    # FunctionDef with nested args
    "def f(a, (b, (c, d)), e=1): pass",
    # FunctionDef with keyword-only args and annotations
    "def f(a: int, *args: str, b, c: float = 1, **kwargs: dict) -> None: pass",
    # ClassDef
    "class C:pass",
    # ClassDef, new style class
    "class C(object): pass",
    # Return
    "def f():return 1",
    # Delete
    "del v",
    # Assign
    "v = 1",
    # AugAssign
    "v += 1",
    # Variable annotations (PEP 526)
    "x: int = 1",
    "(y): str",
    "a.b: c = d, *e",
    # Print
    "print >>f, 1, ",
    # For
    "for v in v:pass",
    # While
    "while v:pass",
    # If
    "if v:pass",
    # Raise
    "raise Exception, 'string'",
    # TryExcept
    "try:\n  pass\nexcept Exception:\n  pass",
    # TryFinally
    "try:\n  pass\nfinally:\n  pass",
    # Assert
    "assert v",
    # Import
    "import sys",
    # ImportFrom
    "from sys import v",
    # Exec
    "exec 'v'",
    # Global
    "global v",
    # Expr
    "1",
    # Pass,
    "pass",
    # Break
    "break",
    # Continue
    "continue",
    # for statements with naked tuples (see http://bugs.python.org/issue6704)
    "for a,b in c: pass",
    "[(a,b) for a,b in c]",
    "((a,b) for a,b in c)",
    "((a,b) for (a,b) in c)",
    # Multiline generator expression (test for .lineno & .col_offset)
    """(
    (
    Aa
    ,
       Bb
    )
    for
    Aa
    ,
    Bb in Cc
    )""",
    # dictcomp
    "{a : b for w in x for m in p if g}",
    # dictcomp with naked tuple
    "{a : b for v,w in x}",
    # setcomp
    "{r for l in x if g}",
    # setcomp with naked tuple
    "{r for l,m in x}",
    # Decorated FunctionDef
    "@deco1\n@deco2()\n@deco3(1)\ndef f(): pass",
    # Decorated ClassDef
    "@deco1\n@deco2()\n@deco3(1)\nclass C: pass",
    # Decorator with generator argument
    "@deco(a for a in b)\ndef f(): pass",
    # AsyncFunctionDef
    "async def f():\n await something()",
    # AsyncFor
    "async def f():\n async for e in i: 1\n else: 2",
    # AsyncWith
    "async def f():\n async with a as b: 1",
    # With
    "with a as b: pass",
    # With of several items, one With per item as in Python 2.7
    "with a as b, c as (d, e): pass",
    # Starred
    "a, *b, (c, *d) = e",
    "for [*a, b] in c: pass",
    # Additional unpacking generalizations (PEP 448)
    "f(*a, *b, k=1, **c, **d)",
    "f(a, *b, c, d=1)",
    "[*a, b, *c]; (*a, b); {*a, b}",
    "{**a, 'b': c, **d}",
    # Raise with a cause (PEP 3134)
    "raise a from b",
    "raise a from None",
    # Asynchronous comprehensions (PEP 530)
    "async def f():\n [i async for b in c]",
    "async def f():\n {i async for b in c if d}",
    "async def f():\n {i: j for b in c async for d in e}",
]

# These are compiled through "single"
# because of overlap with "eval", it just tests what
# can't be tested with "eval"
single_tests = [
    "1+2"
]

# These are compiled through "eval"
# It should test all expressions
eval_tests = [
  # None
  "None",
  # BoolOp
  "a and b",
  # BinOp
  "a + b",
  # UnaryOp
  "not v",
  # Lambda
  "lambda:None",
  # Dict
  "{ 1:2 }",
  # Empty dict
  "{}",
  # Set
  "{None,}",
  # Multiline dict (test for .lineno & .col_offset)
  """{
      1
        :
          2
     }""",
  # ListComp
  "[a for b in c if d]",
  # GeneratorExp
  "(a for b in c if d)",
  # Yield - yield expressions can't work outside a function
  #
  # Compare
  "1 < 2 < 3",
  # Call
  "f(1,2,c=3,*d,**e)",
  # Repr
  "`v`",
  # Num
  "10L",
  # Str
  "'string'",
  # Attribute
  "a.b",
  # Subscript
  "a[b:c]",
  # Name
  "v",
  # List
  "[1,2,3]",
  # Empty list
  "[]",
  # Tuple
  "1,2,3",
  # Tuple
  "(1,2,3)",
  # Empty tuple
  "()",
  # Combination
  "a.b.c.d(a.b[1:2])",

]

# TODO: expr_context, slice, boolop, operator, unaryop, cmpop, comprehension
# excepthandler, arguments, keywords, alias

class AST_Tests(unittest.TestCase):

    def _assertTrueorder(self, ast_node, parent_pos):
        if not isinstance(ast_node, ast.AST) or ast_node._fields is None:
            return
        if isinstance(ast_node, (ast.expr, ast.stmt, ast.excepthandler)):
            node_pos = (ast_node.lineno, ast_node.col_offset)
            self.assertTrue(node_pos >= parent_pos)
            parent_pos = (ast_node.lineno, ast_node.col_offset)
        for name in ast_node._fields:
            value = getattr(ast_node, name)
            if isinstance(value, list):
                for child in value:
                    self._assertTrueorder(child, parent_pos)
            elif value is not None:
                self._assertTrueorder(value, parent_pos)

    def test_AST_objects(self):
        x = ast.AST()
        self.assertEqual(x._fields, ())

        with self.assertRaises(AttributeError):
            x.vararg

        with self.assertRaises(AttributeError):
            x.foobar = 21

        with self.assertRaises(AttributeError):
            ast.AST(lineno=2)

        with self.assertRaises(TypeError):
            # "_ast.AST constructor takes 0 positional arguments"
            ast.AST(2)

    def test_snippets(self):
        for input, output, kind in ((exec_tests, exec_results, "exec"),
                                    (single_tests, single_results, "single"),
                                    (eval_tests, eval_results, "eval")):
            for i, o in itertools.izip(input, output):
                ast_tree = compile(i, "?", kind, ast.PyCF_ONLY_AST)
                self.assertEqual(to_tuple(ast_tree), o)
                self._assertTrueorder(ast_tree, (0, 0))

    def test_slice(self):
        slc = ast.parse("x[::]").body[0].value.slice
        self.assertIsNone(slc.upper)
        self.assertIsNone(slc.lower)
        self.assertIsInstance(slc.step, ast.Name)
        self.assertEqual(slc.step.id, "None")

    def test_from_import(self):
        im = ast.parse("from . import y").body[0]
        self.assertIsNone(im.module)

    def test_non_interned_future_from_ast(self):
        mod = ast.parse("from __future__ import division")
        self.assertIsInstance(mod.body[0], ast.ImportFrom)
        mod.body[0].module = " __future__ ".strip()
        compile(mod, "<test>", "exec")

    def test_base_classes(self):
        self.assertTrue(issubclass(ast.For, ast.stmt))
        self.assertTrue(issubclass(ast.Name, ast.expr))
        self.assertTrue(issubclass(ast.stmt, ast.AST))
        self.assertTrue(issubclass(ast.expr, ast.AST))
        self.assertTrue(issubclass(ast.comprehension, ast.AST))
        self.assertTrue(issubclass(ast.Gt, ast.AST))

    def test_field_attr_existence(self):
        for name, item in ast.__dict__.iteritems():
            if isinstance(item, type) and name != 'AST' and name[0].isupper():
                x = item()
                if isinstance(x, ast.AST):
                    self.assertEqual(type(x._fields), tuple)

    def test_arguments(self):
        x = ast.arguments()
        # the fields of Python 2.7 first, then those of keyword-only
        # parameters and annotations
        self.assertEqual(x._fields, ('args', 'vararg', 'kwarg', 'defaults',
                                     'kwonlyargs', 'kw_defaults',
                                     'annotations', 'varargannotation',
                                     'kwargannotation'))

        with self.assertRaises(AttributeError):
            x.vararg

        x = ast.arguments(1, 2, 3, 4)
        self.assertEqual(x.vararg, 2)

    def test_arguments_of_python_27(self):
        # AST built as for Python 2.7 compiles: parameters as Name and
        # Tuple nodes, without the fields Tauthon adds
        body = [ast.Return(ast.Tuple([ast.Name('a', ast.Load()),
                                      ast.Name('b', ast.Load()),
                                      ast.Name('c', ast.Load())],
                                     ast.Load()))]
        params = [ast.Name('a', ast.Param()),
                  ast.Tuple([ast.Name('b', ast.Store()),
                             ast.Name('c', ast.Store())], ast.Store())]
        for args in (ast.arguments(params, None, None, []),
                     ast.arguments(args=params, vararg=None, kwarg=None,
                                   defaults=[])):
            mod = ast.Module([ast.FunctionDef('f', args, body, [])])
            ast.fix_missing_locations(mod)
            ns = {}
            exec compile(mod, '<test>', 'exec') in ns
            self.assertEqual(ns['f'](1, (2, 3)), (1, 2, 3))
        # and parsing gives the nodes of Python 2.7
        args = ast.parse('def f(a, (b, c)): pass').body[0].args
        self.assertEqual([type(arg) for arg in args.args],
                         [ast.Name, ast.Tuple])
        self.assertEqual(args.args[0].id, 'a')
        self.assertIsInstance(args.args[0].ctx, ast.Param)
        self.assertFalse(hasattr(ast, 'arg'))

    def test_classdef_of_python_27(self):
        # the fields of Python 2.7 first, those of PEP 3115 after them
        self.assertEqual(ast.ClassDef._fields,
                         ('name', 'bases', 'body', 'decorator_list',
                          'keywords', 'starargs', 'kwargs'))
        bases = [ast.Name('object', ast.Load())]
        body = [ast.Assign([ast.Name('x', ast.Store())], ast.Num(1))]
        for cls in (ast.ClassDef('C', bases, body, []),
                    ast.ClassDef(name='C', bases=bases, body=body,
                                 decorator_list=[])):
            mod = ast.Module([cls])
            ast.fix_missing_locations(mod)
            ns = {}
            exec compile(mod, '<test>', 'exec') in ns
            self.assertEqual(ns['C'].x, 1)
            self.assertTrue(issubclass(ns['C'], object))

    def test_call_of_python_27(self):
        # Calls that Python 2.7 can write keep its nodes, with starargs and
        # kwargs; the others (PEP 448) have Starred items in args and
        # keywords without arg.
        call = ast.parse('f(a, k=1, *b, **c)').body[0].value
        self.assertEqual(ast.dump(call),
            "Call(func=Name(id='f', ctx=Load()), "
            "args=[Name(id='a', ctx=Load())], "
            "keywords=[keyword(arg='k', value=Num(n=1))], "
            "starargs=Name(id='b', ctx=Load()), "
            "kwargs=Name(id='c', ctx=Load()))")
        call = ast.parse('f(*a, b, **c, k=1)').body[0].value
        self.assertEqual(ast.dump(call),
            "Call(func=Name(id='f', ctx=Load()), "
            "args=[Starred(value=Name(id='a', ctx=Load()), ctx=Load()), "
            "Name(id='b', ctx=Load())], "
            "keywords=[keyword(arg=None, value=Name(id='c', ctx=Load())), "
            "keyword(arg='k', value=Num(n=1))], "
            "starargs=None, kwargs=None)")
        # AST that mixes both forms compiles too
        call = ast.Call(ast.Name('f', ast.Load()),
                        [ast.Starred(ast.Name('a', ast.Load()), ast.Load()),
                         ast.Num(1)],
                        [ast.keyword(None, ast.Name('d', ast.Load())),
                         ast.keyword('k', ast.Num(2))],
                        ast.Name('b', ast.Load()), ast.Name('c', ast.Load()))
        expr = ast.Expression(call)
        ast.fix_missing_locations(expr)
        ns = {'f': lambda *a, **k: (a, sorted(k.items())), 'a': [0],
              'b': (3,), 'c': {'z': 4}, 'd': {'y': 5}}
        self.assertEqual(eval(compile(expr, '<test>', 'eval'), ns),
                         ((0, 1, 3), [('k', 2), ('y', 5), ('z', 4)]))

    def test_with_of_python_27(self):
        # one With per item as in Python 2.7; async with has a list of
        # items
        self.assertEqual(ast.With._fields,
                         ('context_expr', 'optional_vars', 'body'))
        self.assertEqual(ast.AsyncWith._fields, ('items', 'body'))
        outer = ast.parse('with a as b, c: pass').body[0]
        self.assertEqual((outer.context_expr.id, outer.optional_vars.id),
                         ('a', 'b'))
        inner = outer.body[0]
        self.assertIsInstance(inner, ast.With)
        self.assertEqual((inner.context_expr.id, inner.optional_vars),
                         ('c', None))
        self.assertIsInstance(inner.body[0], ast.Pass)
        log = []
        class Manager(object):
            def __enter__(self):
                log.append('enter')
                return 42
            def __exit__(self, *exc):
                log.append('exit')
        body = [ast.Assign([ast.Name('x', ast.Store())],
                           ast.Name('y', ast.Load()))]
        for with_ in (ast.With(ast.Name('m', ast.Load()),
                               ast.Name('y', ast.Store()), body),
                      ast.With(context_expr=ast.Name('m', ast.Load()),
                               optional_vars=ast.Name('y', ast.Store()),
                               body=body)):
            del log[:]
            mod = ast.Module([with_])
            ast.fix_missing_locations(mod)
            ns = {'m': Manager()}
            exec compile(mod, '<test>', 'exec') in ns
            self.assertEqual(ns['x'], 42)
            self.assertEqual(log, ['enter', 'exit'])

    def test_comprehension_of_python_27(self):
        # is_async (PEP 530) after the fields of Python 2.7
        self.assertEqual(ast.comprehension._fields,
                         ('target', 'iter', 'ifs', 'is_async'))
        elt = ast.Name('x', ast.Load())
        for comp in (ast.comprehension(ast.Name('x', ast.Store()),
                                       ast.Name('y', ast.Load()), []),
                     ast.comprehension(target=ast.Name('x', ast.Store()),
                                       iter=ast.Name('y', ast.Load()),
                                       ifs=[])):
            mod = ast.Expression(ast.ListComp(elt, [comp]))
            ast.fix_missing_locations(mod)
            self.assertEqual(eval(compile(mod, '<test>', 'eval'),
                                  {'y': [1, 2]}), [1, 2])
        comp = ast.parse('[x for x in y]').body[0].value.generators[0]
        self.assertEqual(comp.is_async, 0)

    def test_argannotations(self):
        # annotations of positional parameters, nested ones included, and
        # of keyword-only ones in the order of the source; those of *args
        # and **kwargs as in Python 3.0 to 3.3
        args = ast.parse('def f((a: 1, b), c: 2, *d: 3, e: 4, **f: 5): pass'
                         ).body[0].args
        self.assertEqual([(ann.arg, ann.annotation.n)
                          for ann in args.annotations],
                         [('a', 1), ('c', 2), ('e', 4)])
        self.assertEqual(args.varargannotation.n, 3)
        self.assertEqual(args.kwargannotation.n, 5)
        ns = {}
        exec compile(ast.parse('def f((a: 1, b), c: 2, *d: 3, e: 4, '
                               '**f: 5) -> 6: pass'), '<test>', 'exec') in ns
        self.assertEqual(ns['f'].__annotations__,
                         {'a': 1, 'c': 2, 'd': 3, 'e': 4, 'f': 5,
                          'return': 6})

    def test_field_attr_writable(self):
        x = ast.Num()
        # We can assign to _fields
        x._fields = 666
        self.assertEqual(x._fields, 666)

    def test_classattrs(self):
        x = ast.Num()
        self.assertEqual(x._fields, ('n',))

        with self.assertRaises(AttributeError):
            x.n

        x = ast.Num(42)
        self.assertEqual(x.n, 42)

        with self.assertRaises(AttributeError):
            x.lineno

        with self.assertRaises(AttributeError):
            x.foobar

        x = ast.Num(lineno=2)
        self.assertEqual(x.lineno, 2)

        x = ast.Num(42, lineno=0)
        self.assertEqual(x.lineno, 0)
        self.assertEqual(x._fields, ('n',))
        self.assertEqual(x.n, 42)

        self.assertRaises(TypeError, ast.Num, 1, 2)
        self.assertRaises(TypeError, ast.Num, 1, 2, lineno=0)

    def test_module(self):
        body = [ast.Num(42)]
        x = ast.Module(body)
        self.assertEqual(x.body, body)

    def test_nodeclasses(self):
        # Zero arguments constructor explicitely allowed
        x = ast.BinOp()
        self.assertEqual(x._fields, ('left', 'op', 'right'))

        # Random attribute allowed too
        x.foobarbaz = 5
        self.assertEqual(x.foobarbaz, 5)

        n1 = ast.Num(1)
        n3 = ast.Num(3)
        addop = ast.Add()
        x = ast.BinOp(n1, addop, n3)
        self.assertEqual(x.left, n1)
        self.assertEqual(x.op, addop)
        self.assertEqual(x.right, n3)

        x = ast.BinOp(1, 2, 3)
        self.assertEqual(x.left, 1)
        self.assertEqual(x.op, 2)
        self.assertEqual(x.right, 3)

        x = ast.BinOp(1, 2, 3, lineno=0)
        self.assertEqual(x.left, 1)
        self.assertEqual(x.op, 2)
        self.assertEqual(x.right, 3)
        self.assertEqual(x.lineno, 0)

        # node raises exception when given too many arguments
        self.assertRaises(TypeError, ast.BinOp, 1, 2, 3, 4)
        # node raises exception when given too many arguments
        self.assertRaises(TypeError, ast.BinOp, 1, 2, 3, 4, lineno=0)

        # can set attributes through kwargs too
        x = ast.BinOp(left=1, op=2, right=3, lineno=0)
        self.assertEqual(x.left, 1)
        self.assertEqual(x.op, 2)
        self.assertEqual(x.right, 3)
        self.assertEqual(x.lineno, 0)

        # Random kwargs also allowed
        x = ast.BinOp(1, 2, 3, foobarbaz=42)
        self.assertEqual(x.foobarbaz, 42)

    def test_no_fields(self):
        # this used to fail because Sub._fields was None
        x = ast.Sub()
        self.assertEqual(x._fields, ())

    def test_pickling(self):
        import pickle
        mods = [pickle]
        try:
            import cPickle
            mods.append(cPickle)
        except ImportError:
            pass
        protocols = [0, 1, 2]
        for mod in mods:
            for protocol in protocols:
                for ast in (compile(i, "?", "exec", 0x400) for i in exec_tests):
                    ast2 = mod.loads(mod.dumps(ast, protocol))
                    self.assertEqual(to_tuple(ast2), to_tuple(ast))

    def test_invalid_identitifer(self):
        m = ast.Module([ast.Expr(ast.Name(u"x", ast.Load()))])
        ast.fix_missing_locations(m)
        with self.assertRaises(TypeError) as cm:
            compile(m, "<test>", "exec")
        self.assertIn("identifier must be of type str", str(cm.exception))

    def test_invalid_string(self):
        m = ast.Module([ast.Expr(ast.Str(43))])
        ast.fix_missing_locations(m)
        with self.assertRaises(TypeError) as cm:
            compile(m, "<test>", "exec")
        self.assertIn("string must be of type str or uni", str(cm.exception))

    def test_empty_yield_from(self):
        # Issue 16546: yield from value is not optional.
        empty_yield_from = ast.parse("def f():\n yield from g()")
        empty_yield_from.body[0].body[0].value.value = None
        with self.assertRaises(ValueError) as cm:
            compile(empty_yield_from, "<test>", "exec")
        self.assertIn("field value is required", str(cm.exception))


class ASTHelpers_Test(unittest.TestCase):

    def test_parse(self):
        a = ast.parse('foo(1 + 1)')
        b = compile('foo(1 + 1)', '<unknown>', 'exec', ast.PyCF_ONLY_AST)
        self.assertEqual(ast.dump(a), ast.dump(b))

    def test_dump(self):
        node = ast.parse('spam(eggs, "and cheese")')
        self.assertEqual(ast.dump(node),
            "Module(body=[Expr(value=Call(func=Name(id='spam', ctx=Load()), "
            "args=[Name(id='eggs', ctx=Load()), Str(s='and cheese')], "
            "keywords=[], starargs=None, kwargs=None))])"
        )
        self.assertEqual(ast.dump(node, annotate_fields=False),
            "Module([Expr(Call(Name('spam', Load()), [Name('eggs', Load()), "
            "Str('and cheese')], [], None, None))])"
        )
        self.assertEqual(ast.dump(node, include_attributes=True),
            "Module(body=[Expr(value=Call(func=Name(id='spam', ctx=Load(), "
            "lineno=1, col_offset=0), args=[Name(id='eggs', ctx=Load(), "
            "lineno=1, col_offset=5), Str(s='and cheese', lineno=1, "
            "col_offset=11)], keywords=[], starargs=None, kwargs=None, "
            "lineno=1, col_offset=0), lineno=1, col_offset=0)])"
        )

    def test_copy_location(self):
        src = ast.parse('1 + 1', mode='eval')
        src.body.right = ast.copy_location(ast.Num(2), src.body.right)
        self.assertEqual(ast.dump(src, include_attributes=True),
            'Expression(body=BinOp(left=Num(n=1, lineno=1, col_offset=0), '
            'op=Add(), right=Num(n=2, lineno=1, col_offset=4), lineno=1, '
            'col_offset=0))'
        )

    def test_fix_missing_locations(self):
        src = ast.parse('write("spam")')
        src.body.append(ast.Expr(ast.Call(ast.Name('spam', ast.Load()),
                                          [ast.Str('eggs')], [], None, None)))
        self.assertEqual(src, ast.fix_missing_locations(src))
        self.assertEqual(ast.dump(src, include_attributes=True),
            "Module(body=[Expr(value=Call(func=Name(id='write', ctx=Load(), "
            "lineno=1, col_offset=0), args=[Str(s='spam', lineno=1, "
            "col_offset=6)], keywords=[], starargs=None, kwargs=None, "
            "lineno=1, col_offset=0), lineno=1, col_offset=0), "
            "Expr(value=Call(func=Name(id='spam', ctx=Load(), lineno=1, "
            "col_offset=0), args=[Str(s='eggs', lineno=1, col_offset=0)], "
            "keywords=[], starargs=None, kwargs=None, lineno=1, "
            "col_offset=0), lineno=1, col_offset=0)])"
        )

    def test_increment_lineno(self):
        src = ast.parse('1 + 1', mode='eval')
        self.assertEqual(ast.increment_lineno(src, n=3), src)
        self.assertEqual(ast.dump(src, include_attributes=True),
            'Expression(body=BinOp(left=Num(n=1, lineno=4, col_offset=0), '
            'op=Add(), right=Num(n=1, lineno=4, col_offset=4), lineno=4, '
            'col_offset=0))'
        )
        # issue10869: do not increment lineno of root twice
        src = ast.parse('1 + 1', mode='eval')
        self.assertEqual(ast.increment_lineno(src.body, n=3), src.body)
        self.assertEqual(ast.dump(src, include_attributes=True),
            'Expression(body=BinOp(left=Num(n=1, lineno=4, col_offset=0), '
            'op=Add(), right=Num(n=1, lineno=4, col_offset=4), lineno=4, '
            'col_offset=0))'
        )

    def test_iter_fields(self):
        node = ast.parse('foo()', mode='eval')
        d = dict(ast.iter_fields(node.body))
        self.assertEqual(d.pop('func').id, 'foo')
        self.assertEqual(d, {'keywords': [], 'kwargs': None,
                             'args': [], 'starargs': None})

    def test_iter_child_nodes(self):
        node = ast.parse("spam(23, 42, eggs='leek')", mode='eval')
        self.assertEqual(len(list(ast.iter_child_nodes(node.body))), 4)
        iterator = ast.iter_child_nodes(node.body)
        self.assertEqual(next(iterator).id, 'spam')
        self.assertEqual(next(iterator).n, 23)
        self.assertEqual(next(iterator).n, 42)
        self.assertEqual(ast.dump(next(iterator)),
            "keyword(arg='eggs', value=Str(s='leek'))"
        )

    def test_get_docstring(self):
        node = ast.parse('def foo():\n  """line one\n  line two"""')
        self.assertEqual(ast.get_docstring(node.body[0]),
                         'line one\nline two')

        node = ast.parse('async def foo():\n  """spam\n  ham"""')
        self.assertEqual(ast.get_docstring(node.body[0]), 'spam\nham')

    def test_literal_eval(self):
        self.assertEqual(ast.literal_eval('[1, 2, 3]'), [1, 2, 3])
        self.assertEqual(ast.literal_eval('{"foo": 42}'), {"foo": 42})
        self.assertEqual(ast.literal_eval('(True, False, None)'), (True, False, None))
        self.assertRaises(ValueError, ast.literal_eval, 'foo()')

    def test_literal_eval_issue4907(self):
        self.assertEqual(ast.literal_eval('2j'), 2j)
        self.assertEqual(ast.literal_eval('10 + 2j'), 10 + 2j)
        self.assertEqual(ast.literal_eval('1.5 - 2j'), 1.5 - 2j)
        self.assertRaises(ValueError, ast.literal_eval, '2 + (3 + 4j)')


def test_main():
    with test_support.check_py3k_warnings(("backquote not supported",
                                             SyntaxWarning)):
        test_support.run_unittest(AST_Tests, ASTHelpers_Test)

def main():
    if __name__ != '__main__':
        return
    if sys.argv[1:] == ['-g']:
        for statements, kind in ((exec_tests, "exec"), (single_tests, "single"),
                                 (eval_tests, "eval")):
            print kind+"_results = ["
            for s in statements:
                print repr(to_tuple(compile(s, "?", kind, 0x400)))+","
            print "]"
        print "main()"
        raise SystemExit
    test_main()

#### EVERYTHING BELOW IS GENERATED #####
exec_results = [
('Module', [('Expr', (1, 0), ('Name', (1, 0), 'None', ('Load',)))]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('Pass', (1, 9))], [], None)]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [('Name', (1, 6), 'a', ('Param',))], None, None, [], [], [], [], None, None), [('Pass', (1, 10))], [], None)]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [('Name', (1, 6), 'a', ('Param',))], None, None, [('Num', (1, 8), 0)], [], [], [], None, None), [('Pass', (1, 12))], [], None)]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [], 'args', None, [], [], [], [], None, None), [('Pass', (1, 14))], [], None)]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [], None, 'kwargs', [], [], [], [], None, None), [('Pass', (1, 17))], [], None)]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [('Name', (1, 6), 'a', ('Param',)), ('Name', (1, 9), 'b', ('Param',)), ('Name', (1, 14), 'c', ('Param',)), ('Name', (1, 22), 'd', ('Param',)), ('Name', (1, 28), 'e', ('Param',))], 'args', 'kwargs', [('Num', (1, 11), 1), ('Name', (1, 16), 'None', ('Load',)), ('List', (1, 24), [], ('Load',)), ('Dict', (1, 30), [], [])], [], [], [], None, None), [('Pass', (1, 52))], [], None)]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [('Name', (1, 6), 'a', ('Param',)), ('Tuple', (1, 10), [('Name', (1, 10), 'b', ('Store',)), ('Tuple', (1, 14), [('Name', (1, 14), 'c', ('Store',)), ('Name', (1, 17), 'd', ('Store',))], ('Store',))], ('Store',)), ('Name', (1, 22), 'e', ('Param',))], None, None, [('Num', (1, 24), 1)], [], [], [], None, None), [('Pass', (1, 28))], [], None)]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [('Name', (1, 6), 'a', ('Param',))], 'args', 'kwargs', [], [('Name', (1, 26), 'b', ('Param',)), ('Name', (1, 29), 'c', ('Param',))], [None, ('Num', (1, 40), 1)], [('argannotation', 'a', ('Name', (1, 9), 'int', ('Load',))), ('argannotation', 'c', ('Name', (1, 32), 'float', ('Load',)))], ('Name', (1, 21), 'str', ('Load',)), ('Name', (1, 53), 'dict', ('Load',))), [('Pass', (1, 68))], [], ('Name', (1, 62), 'None', ('Load',)))]),
('Module', [('ClassDef', (1, 0), 'C', [], [('Pass', (1, 8))], [], [], None, None)]),
('Module', [('ClassDef', (1, 0), 'C', [('Name', (1, 8), 'object', ('Load',))], [('Pass', (1, 17))], [], [], None, None)]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('Return', (1, 8), ('Num', (1, 15), 1))], [], None)]),
('Module', [('Delete', (1, 0), [('Name', (1, 4), 'v', ('Del',))])]),
('Module', [('Assign', (1, 0), [('Name', (1, 0), 'v', ('Store',))], ('Num', (1, 4), 1))]),
('Module', [('AugAssign', (1, 0), ('Name', (1, 0), 'v', ('Store',)), ('Add',), ('Num', (1, 5), 1))]),
('Module', [('AnnAssign', (1, 0), ('Name', (1, 0), 'x', ('Store',)), ('Name', (1, 3), 'int', ('Load',)), ('Num', (1, 9), 1), 1)]),
('Module', [('AnnAssign', (1, 0), ('Name', (1, 1), 'y', ('Store',)), ('Name', (1, 5), 'str', ('Load',)), None, 0)]),
('Module', [('AnnAssign', (1, 0), ('Attribute', (1, 0), ('Name', (1, 0), 'a', ('Load',)), 'b', ('Store',)), ('Name', (1, 5), 'c', ('Load',)), ('Tuple', (1, 9), [('Name', (1, 9), 'd', ('Load',)), ('Starred', (1, 12), ('Name', (1, 13), 'e', ('Load',)), ('Load',))], ('Load',)), 0)]),
('Module', [('Print', (1, 0), ('Name', (1, 8), 'f', ('Load',)), [('Num', (1, 11), 1)], False)]),
('Module', [('For', (1, 0), ('Name', (1, 4), 'v', ('Store',)), ('Name', (1, 9), 'v', ('Load',)), [('Pass', (1, 11))], [])]),
('Module', [('While', (1, 0), ('Name', (1, 6), 'v', ('Load',)), [('Pass', (1, 8))], [])]),
('Module', [('If', (1, 0), ('Name', (1, 3), 'v', ('Load',)), [('Pass', (1, 5))], [])]),
('Module', [('Raise', (1, 0), ('Name', (1, 6), 'Exception', ('Load',)), ('Str', (1, 17), 'string'), None, None)]),
('Module', [('TryExcept', (1, 0), [('Pass', (2, 2))], [('ExceptHandler', (3, 0), ('Name', (3, 7), 'Exception', ('Load',)), None, [('Pass', (4, 2))])], [])]),
('Module', [('TryFinally', (1, 0), [('Pass', (2, 2))], [('Pass', (4, 2))])]),
('Module', [('Assert', (1, 0), ('Name', (1, 7), 'v', ('Load',)), None)]),
('Module', [('Import', (1, 0), [('alias', 'sys', None)])]),
('Module', [('ImportFrom', (1, 0), 'sys', [('alias', 'v', None)], 0)]),
('Module', [('Exec', (1, 0), ('Str', (1, 5), 'v'), None, None)]),
('Module', [('Global', (1, 0), ['v'])]),
('Module', [('Expr', (1, 0), ('Num', (1, 0), 1))]),
('Module', [('Pass', (1, 0))]),
('Module', [('Break', (1, 0))]),
('Module', [('Continue', (1, 0))]),
('Module', [('For', (1, 0), ('Tuple', (1, 4), [('Name', (1, 4), 'a', ('Store',)), ('Name', (1, 6), 'b', ('Store',))], ('Store',)), ('Name', (1, 11), 'c', ('Load',)), [('Pass', (1, 14))], [])]),
('Module', [('Expr', (1, 0), ('ListComp', (1, 1), ('Tuple', (1, 2), [('Name', (1, 2), 'a', ('Load',)), ('Name', (1, 4), 'b', ('Load',))], ('Load',)), [('comprehension', ('Tuple', (1, 11), [('Name', (1, 11), 'a', ('Store',)), ('Name', (1, 13), 'b', ('Store',))], ('Store',)), ('Name', (1, 18), 'c', ('Load',)), [], 0)]))]),
('Module', [('Expr', (1, 0), ('GeneratorExp', (1, 1), ('Tuple', (1, 2), [('Name', (1, 2), 'a', ('Load',)), ('Name', (1, 4), 'b', ('Load',))], ('Load',)), [('comprehension', ('Tuple', (1, 11), [('Name', (1, 11), 'a', ('Store',)), ('Name', (1, 13), 'b', ('Store',))], ('Store',)), ('Name', (1, 18), 'c', ('Load',)), [], 0)]))]),
('Module', [('Expr', (1, 0), ('GeneratorExp', (1, 1), ('Tuple', (1, 2), [('Name', (1, 2), 'a', ('Load',)), ('Name', (1, 4), 'b', ('Load',))], ('Load',)), [('comprehension', ('Tuple', (1, 12), [('Name', (1, 12), 'a', ('Store',)), ('Name', (1, 14), 'b', ('Store',))], ('Store',)), ('Name', (1, 20), 'c', ('Load',)), [], 0)]))]),
('Module', [('Expr', (1, 0), ('GeneratorExp', (2, 4), ('Tuple', (3, 4), [('Name', (3, 4), 'Aa', ('Load',)), ('Name', (5, 7), 'Bb', ('Load',))], ('Load',)), [('comprehension', ('Tuple', (8, 4), [('Name', (8, 4), 'Aa', ('Store',)), ('Name', (10, 4), 'Bb', ('Store',))], ('Store',)), ('Name', (10, 10), 'Cc', ('Load',)), [], 0)]))]),
('Module', [('Expr', (1, 0), ('DictComp', (1, 1), ('Name', (1, 1), 'a', ('Load',)), ('Name', (1, 5), 'b', ('Load',)), [('comprehension', ('Name', (1, 11), 'w', ('Store',)), ('Name', (1, 16), 'x', ('Load',)), [], 0), ('comprehension', ('Name', (1, 22), 'm', ('Store',)), ('Name', (1, 27), 'p', ('Load',)), [('Name', (1, 32), 'g', ('Load',))], 0)]))]),
('Module', [('Expr', (1, 0), ('DictComp', (1, 1), ('Name', (1, 1), 'a', ('Load',)), ('Name', (1, 5), 'b', ('Load',)), [('comprehension', ('Tuple', (1, 11), [('Name', (1, 11), 'v', ('Store',)), ('Name', (1, 13), 'w', ('Store',))], ('Store',)), ('Name', (1, 18), 'x', ('Load',)), [], 0)]))]),
('Module', [('Expr', (1, 0), ('SetComp', (1, 1), ('Name', (1, 1), 'r', ('Load',)), [('comprehension', ('Name', (1, 7), 'l', ('Store',)), ('Name', (1, 12), 'x', ('Load',)), [('Name', (1, 17), 'g', ('Load',))], 0)]))]),
('Module', [('Expr', (1, 0), ('SetComp', (1, 1), ('Name', (1, 1), 'r', ('Load',)), [('comprehension', ('Tuple', (1, 7), [('Name', (1, 7), 'l', ('Store',)), ('Name', (1, 9), 'm', ('Store',))], ('Store',)), ('Name', (1, 14), 'x', ('Load',)), [], 0)]))]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('Pass', (4, 9))], [('Name', (1, 1), 'deco1', ('Load',)), ('Call', (2, 1), ('Name', (2, 1), 'deco2', ('Load',)), [], [], None, None), ('Call', (3, 1), ('Name', (3, 1), 'deco3', ('Load',)), [('Num', (3, 7), 1)], [], None, None)], None)]),
('Module', [('ClassDef', (1, 0), 'C', [], [('Pass', (4, 9))], [('Name', (1, 1), 'deco1', ('Load',)), ('Call', (2, 1), ('Name', (2, 1), 'deco2', ('Load',)), [], [], None, None), ('Call', (3, 1), ('Name', (3, 1), 'deco3', ('Load',)), [('Num', (3, 7), 1)], [], None, None)], [], None, None)]),
('Module', [('FunctionDef', (1, 0), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('Pass', (2, 9))], [('Call', (1, 1), ('Name', (1, 1), 'deco', ('Load',)), [('GeneratorExp', (1, 6), ('Name', (1, 6), 'a', ('Load',)), [('comprehension', ('Name', (1, 12), 'a', ('Store',)), ('Name', (1, 17), 'b', ('Load',)), [], 0)])], [], None, None)], None)]),
('Module', [('AsyncFunctionDef', (1, 6), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('Expr', (2, 1), ('Await', (2, 1), ('Call', (2, 7), ('Name', (2, 7), 'something', ('Load',)), [], [], None, None)))], [], None)]),
('Module', [('AsyncFunctionDef', (1, 6), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('AsyncFor', (2, 7), ('Name', (2, 11), 'e', ('Store',)), ('Name', (2, 16), 'i', ('Load',)), [('Expr', (2, 19), ('Num', (2, 19), 1))], [('Expr', (3, 7), ('Num', (3, 7), 2))])], [], None)]),
('Module', [('AsyncFunctionDef', (1, 6), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('AsyncWith', (2, 7), [('withitem', ('Name', (2, 12), 'a', ('Load',)), ('Name', (2, 17), 'b', ('Store',)))], [('Expr', (2, 20), ('Num', (2, 20), 1))])], [], None)]),
('Module', [('With', (1, 5), ('Name', (1, 5), 'a', ('Load',)), ('Name', (1, 10), 'b', ('Store',)), [('Pass', (1, 13))])]),
('Module', [('With', (1, 5), ('Name', (1, 5), 'a', ('Load',)), ('Name', (1, 10), 'b', ('Store',)), [('With', (1, 13), ('Name', (1, 13), 'c', ('Load',)), ('Tuple', (1, 19), [('Name', (1, 19), 'd', ('Store',)), ('Name', (1, 22), 'e', ('Store',))], ('Store',)), [('Pass', (1, 26))])])]),
('Module', [('Assign', (1, 0), [('Tuple', (1, 0), [('Name', (1, 0), 'a', ('Store',)), ('Starred', (1, 3), ('Name', (1, 4), 'b', ('Store',)), ('Store',)), ('Tuple', (1, 8), [('Name', (1, 8), 'c', ('Store',)), ('Starred', (1, 11), ('Name', (1, 12), 'd', ('Store',)), ('Store',))], ('Store',))], ('Store',))], ('Name', (1, 17), 'e', ('Load',)))]),
('Module', [('For', (1, 0), ('List', (1, 4), [('Starred', (1, 5), ('Name', (1, 6), 'a', ('Store',)), ('Store',)), ('Name', (1, 9), 'b', ('Store',))], ('Store',)), ('Name', (1, 15), 'c', ('Load',)), [('Pass', (1, 18))], [])]),
('Module', [('Expr', (1, 0), ('Call', (1, 0), ('Name', (1, 0), 'f', ('Load',)), [('Starred', (1, 2), ('Name', (1, 3), 'a', ('Load',)), ('Load',)), ('Starred', (1, 6), ('Name', (1, 7), 'b', ('Load',)), ('Load',))], [('keyword', 'k', ('Num', (1, 12), 1)), ('keyword', None, ('Name', (1, 17), 'c', ('Load',))), ('keyword', None, ('Name', (1, 22), 'd', ('Load',)))], None, None))]),
('Module', [('Expr', (1, 0), ('Call', (1, 0), ('Name', (1, 0), 'f', ('Load',)), [('Name', (1, 2), 'a', ('Load',)), ('Starred', (1, 5), ('Name', (1, 6), 'b', ('Load',)), ('Load',)), ('Name', (1, 9), 'c', ('Load',))], [('keyword', 'd', ('Num', (1, 14), 1))], None, None))]),
('Module', [('Expr', (1, 0), ('List', (1, 0), [('Starred', (1, 1), ('Name', (1, 2), 'a', ('Load',)), ('Load',)), ('Name', (1, 5), 'b', ('Load',)), ('Starred', (1, 8), ('Name', (1, 9), 'c', ('Load',)), ('Load',))], ('Load',))), ('Expr', (1, 13), ('Tuple', (1, 14), [('Starred', (1, 14), ('Name', (1, 15), 'a', ('Load',)), ('Load',)), ('Name', (1, 18), 'b', ('Load',))], ('Load',))), ('Expr', (1, 22), ('Set', (1, 22), [('Starred', (1, 23), ('Name', (1, 24), 'a', ('Load',)), ('Load',)), ('Name', (1, 27), 'b', ('Load',))]))]),
('Module', [('Expr', (1, 0), ('Dict', (1, 0), [None, ('Str', (1, 6), 'b'), None], [('Name', (1, 3), 'a', ('Load',)), ('Name', (1, 11), 'c', ('Load',)), ('Name', (1, 16), 'd', ('Load',))]))]),
('Module', [('Raise', (1, 0), ('Name', (1, 6), 'a', ('Load',)), None, None, ('Name', (1, 13), 'b', ('Load',)))]),
('Module', [('Raise', (1, 0), ('Name', (1, 6), 'a', ('Load',)), None, None, ('Name', (1, 13), 'None', ('Load',)))]),
('Module', [('AsyncFunctionDef', (1, 6), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('Expr', (2, 1), ('ListComp', (2, 2), ('Name', (2, 2), 'i', ('Load',)), [('comprehension', ('Name', (2, 14), 'b', ('Store',)), ('Name', (2, 19), 'c', ('Load',)), [], 1)]))], [], None)]),
('Module', [('AsyncFunctionDef', (1, 6), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('Expr', (2, 1), ('SetComp', (2, 2), ('Name', (2, 2), 'i', ('Load',)), [('comprehension', ('Name', (2, 14), 'b', ('Store',)), ('Name', (2, 19), 'c', ('Load',)), [('Name', (2, 24), 'd', ('Load',))], 1)]))], [], None)]),
('Module', [('AsyncFunctionDef', (1, 6), 'f', ('arguments', [], None, None, [], [], [], [], None, None), [('Expr', (2, 1), ('DictComp', (2, 2), ('Name', (2, 2), 'i', ('Load',)), ('Name', (2, 5), 'j', ('Load',)), [('comprehension', ('Name', (2, 11), 'b', ('Store',)), ('Name', (2, 16), 'c', ('Load',)), [], 0), ('comprehension', ('Name', (2, 28), 'd', ('Store',)), ('Name', (2, 33), 'e', ('Load',)), [], 1)]))], [], None)]),
]
single_results = [
('Interactive', [('Expr', (1, 0), ('BinOp', (1, 0), ('Num', (1, 0), 1), ('Add',), ('Num', (1, 2), 2)))]),
]
eval_results = [
('Expression', ('Name', (1, 0), 'None', ('Load',))),
('Expression', ('BoolOp', (1, 0), ('And',), [('Name', (1, 0), 'a', ('Load',)), ('Name', (1, 6), 'b', ('Load',))])),
('Expression', ('BinOp', (1, 0), ('Name', (1, 0), 'a', ('Load',)), ('Add',), ('Name', (1, 4), 'b', ('Load',)))),
('Expression', ('UnaryOp', (1, 0), ('Not',), ('Name', (1, 4), 'v', ('Load',)))),
('Expression', ('Lambda', (1, 0), ('arguments', [], None, None, [], [], [], [], None, None), ('Name', (1, 7), 'None', ('Load',)))),
('Expression', ('Dict', (1, 0), [('Num', (1, 2), 1)], [('Num', (1, 4), 2)])),
('Expression', ('Dict', (1, 0), [], [])),
('Expression', ('Set', (1, 0), [('Name', (1, 1), 'None', ('Load',))])),
('Expression', ('Dict', (1, 0), [('Num', (2, 6), 1)], [('Num', (4, 10), 2)])),
('Expression', ('ListComp', (1, 1), ('Name', (1, 1), 'a', ('Load',)), [('comprehension', ('Name', (1, 7), 'b', ('Store',)), ('Name', (1, 12), 'c', ('Load',)), [('Name', (1, 17), 'd', ('Load',))], 0)])),
('Expression', ('GeneratorExp', (1, 1), ('Name', (1, 1), 'a', ('Load',)), [('comprehension', ('Name', (1, 7), 'b', ('Store',)), ('Name', (1, 12), 'c', ('Load',)), [('Name', (1, 17), 'd', ('Load',))], 0)])),
('Expression', ('Compare', (1, 0), ('Num', (1, 0), 1), [('Lt',), ('Lt',)], [('Num', (1, 4), 2), ('Num', (1, 8), 3)])),
('Expression', ('Call', (1, 0), ('Name', (1, 0), 'f', ('Load',)), [('Num', (1, 2), 1), ('Num', (1, 4), 2)], [('keyword', 'c', ('Num', (1, 8), 3))], ('Name', (1, 11), 'd', ('Load',)), ('Name', (1, 15), 'e', ('Load',)))),
('Expression', ('Repr', (1, 0), ('Name', (1, 1), 'v', ('Load',)))),
('Expression', ('Num', (1, 0), 10L)),
('Expression', ('Str', (1, 0), 'string')),
('Expression', ('Attribute', (1, 0), ('Name', (1, 0), 'a', ('Load',)), 'b', ('Load',))),
('Expression', ('Subscript', (1, 0), ('Name', (1, 0), 'a', ('Load',)), ('Slice', ('Name', (1, 2), 'b', ('Load',)), ('Name', (1, 4), 'c', ('Load',)), None), ('Load',))),
('Expression', ('Name', (1, 0), 'v', ('Load',))),
('Expression', ('List', (1, 0), [('Num', (1, 1), 1), ('Num', (1, 3), 2), ('Num', (1, 5), 3)], ('Load',))),
('Expression', ('List', (1, 0), [], ('Load',))),
('Expression', ('Tuple', (1, 0), [('Num', (1, 0), 1), ('Num', (1, 2), 2), ('Num', (1, 4), 3)], ('Load',))),
('Expression', ('Tuple', (1, 1), [('Num', (1, 1), 1), ('Num', (1, 3), 2), ('Num', (1, 5), 3)], ('Load',))),
('Expression', ('Tuple', (1, 0), [], ('Load',))),
('Expression', ('Call', (1, 0), ('Attribute', (1, 0), ('Attribute', (1, 0), ('Attribute', (1, 0), ('Name', (1, 0), 'a', ('Load',)), 'b', ('Load',)), 'c', ('Load',)), 'd', ('Load',)), [('Subscript', (1, 8), ('Attribute', (1, 8), ('Name', (1, 8), 'a', ('Load',)), 'b', ('Load',)), ('Slice', ('Num', (1, 12), 1), ('Num', (1, 14), 2), None), ('Load',))], [], None, None)),
]
main()
