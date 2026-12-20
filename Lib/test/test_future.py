# Test various flavors of legal and illegal future statements

import __future__
import sys
import unittest
from test import test_support
from textwrap import dedent
import re

rx = re.compile('\((\S+).py, line (\d+)')

def get_error_location(msg):
    mo = rx.search(str(msg))
    return mo.group(1, 2)

class FutureTest(unittest.TestCase):

    def test_future1(self):
        test_support.unload('test_future1')
        from test import test_future1
        self.assertEqual(test_future1.result, 6)

    def test_future2(self):
        test_support.unload('test_future2')
        from test import test_future2
        self.assertEqual(test_future2.result, 6)

    def test_future3(self):
        test_support.unload('test_future3')
        from test import test_future3

    def test_badfuture3(self):
        try:
            from test import badsyntax_future3
        except SyntaxError, msg:
            self.assertEqual(get_error_location(msg), ("badsyntax_future3", '3'))
        else:
            self.fail("expected exception didn't occur")

    def test_badfuture4(self):
        try:
            from test import badsyntax_future4
        except SyntaxError, msg:
            self.assertEqual(get_error_location(msg), ("badsyntax_future4", '3'))
        else:
            self.fail("expected exception didn't occur")

    def test_badfuture5(self):
        try:
            from test import badsyntax_future5
        except SyntaxError, msg:
            self.assertEqual(get_error_location(msg), ("badsyntax_future5", '4'))
        else:
            self.fail("expected exception didn't occur")

    def test_badfuture6(self):
        try:
            from test import badsyntax_future6
        except SyntaxError, msg:
            self.assertEqual(get_error_location(msg), ("badsyntax_future6", '3'))
        else:
            self.fail("expected exception didn't occur")

    def test_badfuture7(self):
        try:
            from test import badsyntax_future7
        except SyntaxError, msg:
            self.assertEqual(get_error_location(msg), ("badsyntax_future7", '3'))
        else:
            self.fail("expected exception didn't occur")

    def test_badfuture8(self):
        try:
            from test import badsyntax_future8
        except SyntaxError, msg:
            self.assertEqual(get_error_location(msg), ("badsyntax_future8", '3'))
        else:
            self.fail("expected exception didn't occur")

    def test_badfuture9(self):
        try:
            from test import badsyntax_future9
        except SyntaxError, msg:
            self.assertEqual(get_error_location(msg), ("badsyntax_future9", '3'))
        else:
            self.fail("expected exception didn't occur")

    def test_parserhack(self):
        # test that the parser.c::future_hack function works as expected
        # Note: although this test must pass, it's not testing the original
        #       bug as of 2.6 since the with statement is not optional and
        #       the parser hack disabled. If a new keyword is introduced in
        #       2.6, change this to refer to the new future import.
        try:
            exec "from __future__ import print_function; print 0"
        except SyntaxError:
            pass
        else:
            self.fail("syntax error didn't occur")

        try:
            exec "from __future__ import (print_function); print 0"
        except SyntaxError:
            pass
        else:
            self.fail("syntax error didn't occur")

    def test_multiple_features(self):
        test_support.unload("test.test_future5")
        from test import test_future5

    def test_unicode_literals_exec(self):
        scope = {}
        exec "from __future__ import unicode_literals; x = ''" in scope
        self.assertIsInstance(scope["x"], unicode)


class AnnotationsFutureTestCase(unittest.TestCase):
    template = dedent(
        """
        from __future__ import annotations
        def f() -> {ann}:
            pass
        def g(arg: {ann}) -> None:
            pass
        async def f2() -> {ann}:
            pass
        async def g2(arg: {ann}) -> None:
            pass
        class H:
            var: {ann}
            object.attr: {ann}
        var: {ann}
        var2: {ann} = None
        object.attr: {ann}
        """
    )

    def getActual(self, annotation):
        scope = {}
        exec self.template.format(ann=annotation) in {}, scope
        func_ret_ann = scope['f'].__annotations__['return']
        func_arg_ann = scope['g'].__annotations__['arg']
        async_func_ret_ann = scope['f2'].__annotations__['return']
        async_func_arg_ann = scope['g2'].__annotations__['arg']
        class_var_ann = scope['H'].__annotations__['var']
        var_ann1 = scope['__annotations__']['var']
        var_ann2 = scope['__annotations__']['var2']
        self.assertIs(type(func_ret_ann), str)
        self.assertEqual(func_ret_ann, func_arg_ann)
        self.assertEqual(func_ret_ann, async_func_ret_ann)
        self.assertEqual(func_ret_ann, async_func_arg_ann)
        self.assertEqual(func_ret_ann, class_var_ann)
        self.assertEqual(func_ret_ann, var_ann1)
        self.assertEqual(func_ret_ann, var_ann2)
        return func_ret_ann

    def assertAnnotationEqual(
        self, annotation, expected=None, drop_parens=False, is_tuple=False,
    ):
        actual = self.getActual(annotation)
        if expected is None:
            expected = annotation if not is_tuple else annotation[1:-1]
        if drop_parens:
            self.assertNotEqual(actual, expected)
            actual = actual.replace("(", "").replace(")", "")

        self.assertEqual(actual, expected)

    def test_annotations(self):
        eq = self.assertAnnotationEqual
        eq("'some_string'")
        eq("u'some_string'")
        eq("b'\\xa3'", "'\\xa3'")
        eq('Name')
        eq('None')
        eq('True')
        eq('False')
        eq('1')
        eq('1.0')
        eq('1j')
        eq('True or False')
        eq('True or False or None')
        eq('True and False')
        eq('True and False and None')
        eq('Name1 and Name2 or Name3')
        eq('Name1 and (Name2 or Name3)')
        eq('Name1 or Name2 and Name3')
        eq('(Name1 or Name2) and Name3')
        eq('Name1 and Name2 or Name3 and Name4')
        eq('Name1 or Name2 and Name3 or Name4')
        eq('a + b + (c + d)')
        eq('a * b * (c * d)')
        eq('(a ** b) ** c ** d')
        eq('v1 << 2')
        eq('1 >> v2')
        eq('1 % finished')
        eq('1 + v2 - v3 * 4 ^ 5 ** v6 / 7 // 8')
        eq('not great')
        eq('not not great')
        eq('~great')
        eq('+value')
        eq('++value')
        eq('-1')
        eq('~int and not v1 ^ 123 + v2 | True')
        eq('a + (not b)')
        eq('lambda: None')
        eq('lambda arg: None')
        eq('lambda a=True: a')
        eq('lambda a, b, c=True: a')
        eq("lambda a, b, c=True, *, d=1 << v2, e='str': a")
        eq("lambda a, b, c=True, *vararg, d, e='str', **kwargs: a + b")
        eq('lambda x: lambda y: x + y')
        eq('1 if True else 2')
        eq('str or None if int or True else str or bytes or None')
        eq('str or None if (1 if True else 2) else str or bytes or None')
        eq("0 if not x else 1 if x > 0 else -1")
        eq("(1 if x > 0 else -1) if x else 0")
        eq("{'2.7': dead, '3.7': long_live or die_hard}")
        eq("{'2.7': dead, '3.7': long_live or die_hard, **{'3.6': verygood}}")
        eq("{**a, **b, **c}")
        eq("{'2.7', '3.6', '3.7', '3.8', '3.9', '4.0' if gilectomy else '3.10'}")
        eq("{*a, *b, *c}")
        eq("({'a': 'b'}, True or False, +value, 'string', b'bytes') or None",
           "({'a': 'b'}, True or False, +value, 'string', 'bytes') or None")
        eq("()")
        eq("(a,)")
        eq("(a, b)")
        eq("(a, b, c)")
        eq("(*a, *b, *c)")
        eq("[]")
        eq("[1, 2, 3, 4, 5, 6, 7, 8, 9, 10 or A, 11 or B, 12 or C]")
        eq("[*a, *b, *c]")
        eq("{i for i in (1, 2, 3)}")
        eq("{i ** 2 for i in (1, 2, 3)}")
        eq("{i ** 2 for i, _ in ((1, 'a'), (2, 'b'), (3, 'c'))}")
        eq("{i ** 2 + j for i in (1, 2, 3) for j in (1, 2, 3)}")
        eq("[i for i in (1, 2, 3)]")
        eq("[i ** 2 for i in (1, 2, 3)]")
        eq("[i ** 2 for i, _ in ((1, 'a'), (2, 'b'), (3, 'c'))]")
        eq("[i ** 2 + j for i in (1, 2, 3) for j in (1, 2, 3)]")
        eq("(i for i in (1, 2, 3))")
        eq("(i ** 2 for i in (1, 2, 3))")
        eq("(i ** 2 for i, _ in ((1, 'a'), (2, 'b'), (3, 'c')))")
        eq("(i ** 2 + j for i in (1, 2, 3) for j in (1, 2, 3))")
        eq("{i: 0 for i in (1, 2, 3)}")
        eq("{i: j for i, j in ((1, 'a'), (2, 'b'), (3, 'c'))}")
        eq("[(x, y) for x, y in (a, b)]")
        eq("[(x,) for x, in (a,)]")
        eq("Python3 > Python2 > COBOL")
        eq("Life is Life")
        eq("call()")
        eq("call(arg)")
        eq("call(kwarg='hey')")
        eq("call(arg, kwarg='hey')")
        eq("call(arg, *args, another, kwarg='hey')")
        eq("call(arg, another, kwarg='hey', **kwargs, kwarg2='ho')")
        eq("lukasz.langa.pl")
        eq("call.me(maybe)")
        eq("1 .real")
        eq("1.0 .real")
        eq("list[str]")
        eq("dict[str, int]")
        eq("set[str,]")
        eq("tuple[str, ...]")
        eq("tuple[(str, *types)]")
        eq("tuple[xx:yy, (*types,)]")
        eq("tuple[str, int, (str, int)]")
        eq("tuple[(*int, str, str, (str, int))]")
        eq("tuple[str, int, float, dict[str, int]]")
        eq("slice[0]")
        eq("slice[0:1]")
        eq("slice[0:1:2]")
        eq("slice[:]")
        eq("slice[:-1]")
        eq("slice[1:]")
        eq("slice[::-1]")
        eq("slice[:,]")
        eq("slice[1:2,]")
        eq("slice[1:2:3,]")
        eq("slice[1:2, 1]")
        eq("slice[1:2, 2, 3]")
        eq("slice[()]")
        eq("slice[a, b:c, d:e:f]")
        eq("slice[(x for x in a)]")
        eq('str or None if sys.version_info[0] > (3,) else str or bytes or None')
        eq("f'f-string without formatted values is just a string'")
        eq("f'{{NOT a formatted value}}'")
        eq("f'some f-string with {a} {few():.2f} {formatted.values!r}'")
        eq('''f"{f'{nested} inner'} outer"''')
        eq("f'space between opening braces: { {a for a in (1, 2, 3)}}'")
        eq("f'{(lambda x: x)}'")
        eq("f'{(None if a else lambda x: x)}'")
        eq("f'{x}'")
        eq("f'{x!r}'")
        eq("f'{x!a}'")
        eq('(yield from outside_of_generator)')
        eq('(yield)')
        eq('(yield a + b)')
        eq('[x for x in (a if b else c)]')
        eq('[x for x in a if (b if c else d)]')
        eq('f(x for x in a)')
        eq('f(1, (x for x in a))')
        eq('f((x for x in a), 2)')
        eq('(((a)))', 'a')
        eq('(((a, b)))', '(a, b)')
        eq("1 + 2 + 3")

    def test_python2_syntax(self):
        eq = self.assertAnnotationEqual
        # Python 2 makes "-1" a number, which keeps its parentheses.
        eq('(-1) ** 2')
        eq('2 ** -1', '2 ** (-1)')
        eq('x - -1')
        eq('(-1).real', '(-1) .real')
        eq('-1.5 .real')
        eq('-1j')
        eq('10L')
        eq('-10L')
        eq('0777', '511')
        eq('`x`')
        eq('`a, b`')
        eq('`(a, b)`', '`a, b`')
        eq("u'\\xe4'")
        eq('a <> b', 'a != b')
        eq('[x for x in 1, 2]', '[x for x in (1, 2)]')
        eq('[x for x in y if lambda: 1]', '[x for x in y if (lambda: 1)]')
        # The calls of Python 2.7, with *args before the keyword arguments
        eq('f(a, *b, c=1, **d)')
        eq('f(a, b=1, *c)', 'f(a, *c, b=1)')
        eq('f(*a, **k)')
        eq('f(**k)')
        eq('f(*a or b, **c or d)')
        # nested parameters
        eq('lambda (a, b): a')
        eq('lambda (a, (b, c)), d=1: a')
        eq('lambda (a,): a')
        eq('lambda *a: a')
        eq('lambda **k: k')
        eq('lambda *, a: a')
        # Ellipsis is a slice in Python 2.
        eq('x[...]')
        eq('x[..., 1]')
        eq('x[:, ...]')
        eq('x[1:2:]', 'x[1:2:None]')

    def test_fstring_debug_annotations(self):
        # f-strings with '=' don't round trip very well, so set the expected
        # result explicitely.
        self.assertAnnotationEqual("f'{x=!r}'", expected="f'x={x!r}'")
        self.assertAnnotationEqual("f'{x=:}'", expected="f'x={x:}'")
        self.assertAnnotationEqual("f'{x=:.2f}'", expected="f'x={x:.2f}'")
        self.assertAnnotationEqual("f'{x=!r}'", expected="f'x={x!r}'")
        self.assertAnnotationEqual("f'{x=!a}'", expected="f'x={x!a}'")
        self.assertAnnotationEqual("f'{x=!s:*^20}'", expected="f'x={x!s:*^20}'")

    def test_infinity_numbers(self):
        inf = "1e" + repr(sys.float_info.max_10_exp + 1)
        infj = inf + "j"
        self.assertAnnotationEqual("1e1000", expected=inf)
        self.assertAnnotationEqual("1e1000j", expected=infj)
        self.assertAnnotationEqual("-1e1000", expected="-" + inf)
        self.assertAnnotationEqual("3+1e1000j", expected="3 + " + infj)
        self.assertAnnotationEqual("(1e1000, 1e1000j)",
                                   expected="(%s, %s)" % (inf, infj))
        self.assertAnnotationEqual("'inf'")
        self.assertAnnotationEqual(
            "('inf', 1e1000, 'infxxx', 1e1000j)",
            expected="('inf', %s, 'infxxx', %s)" % (inf, infj))
        self.assertAnnotationEqual("(1e1000, (1e1000j,))",
                                   expected="(%s, (%s,))" % (inf, infj))

    def test_annotation_with_complex_target(self):
        with self.assertRaises(SyntaxError):
            exec(
                "from __future__ import annotations\n"
                "object.__debug__: int"
            )

    def test_unicode_fstrings(self):
        # With unicode_literals an f-string is unicode, which one without it
        # cannot be, so it becomes the sum of its parts.
        def eq(annotation, expected):
            scope = {}
            exec ("from __future__ import annotations, unicode_literals\n"
                  "var: %s\n" % annotation) in scope
            self.assertEqual(scope['__annotations__']['var'], expected)
        eq("f'a{x}'", "(u'a' + u'{0}'.format(x))")
        eq("f'{x!r:>{w}}{{}}'",
           "(u'{0:{1}}'.format(`x`, (u'>' + u'{0}'.format(w))) + u'{}')")
        eq("f'-{x!s}{y!a}'",
           "(u'-' + u'{0}'.format(b'%s' % (x,)) + u'{0}'.format(`y`))")
        # without a unicode literal part it is a byte string
        eq("f'{x}'", "f'{x}'")
        eq("f'ab'", "u'ab'")
        eq("f'{x:\\xb7>6}'", "u'{0:{1}}'.format(x, u'\\xb7>6')")
        # bytes that are not ASCII raise UnicodeDecodeError, as in the f-string
        eq("f'a{x}' b'\\xff'", "(u'a' + u'{0}'.format(x) + '\\xff')")

    def test_same_values(self):
        # The text gives the value of the annotation, and its type, when it
        # is evaluated without the future features of the module.
        names = dict(x=42, w=6, y=u'\xe4', d={'a': 1})
        expressions = [
            u"'abc'", u"'\xe4'", u"b'\xe4'", u"u'\xe4'", u"`y`",
            u"(-1) ** 2", u"2 ** -1", u"-1 .real", u"7 // 2", u"5L",
            u"f'a{x}'", u"f'\xe4{x}'", u"f'{x}'", u"f'{x:>{w}}'",
            u"f'{x:\xb7>6}'", u"f'{x:{w}}\xe4'", u"f'{{}}{x!r}'", u"f'{y}'",
            u"f'{y:>3}'", u"f'{x:{w}\xb7<}'", u"f'''a\nb{x}'''", u"f'{x=}'",
            u"f'{x!s}{y!s}{x!r}{y!a}'", u"f'{(lambda: 1)()}'",
            u"f'{x:>{w}.{w}}'", u"f'ab'", u"f''", u"f'{x}' '\xe4'", u"f'{x:}'",
            u"f'a{x}' b'\xe4'",
            u"[f'{i}' for i in range(3)]", u"{k: v for k, v in d.items()}",
        ]
        for features in [(), ('unicode_literals',), ('print_function',)]:
            flags = 0
            for feature in features:
                flags |= getattr(__future__, feature).compiler_flag
            for expression in expressions:
                source = u'from __future__ import annotations\n'
                for feature in features:
                    source += u'from __future__ import %s\n' % feature
                source += u'var: (%s)\n' % expression
                scope = {}
                exec compile(source, 'm', 'exec') in scope
                text = scope['__annotations__']['var']
                code = compile(expression, 'e', 'eval', flags, True)
                try:
                    want = eval(code, dict(names))
                except ValueError as e:
                    # the UTF-8 bytes of a byte f-string as a format spec
                    self.assertRaises(type(e), eval, text, dict(names))
                    continue
                got = eval(compile(text, 't', 'eval', 0, True), dict(names))
                self.assertEqual((got, type(got)), (want, type(want)),
                                 (features, expression, text))


def test_main():
    test_support.run_unittest(FutureTest, AnnotationsFutureTestCase)

if __name__ == "__main__":
    test_main()
