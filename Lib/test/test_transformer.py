import unittest
from test import test_support

# Silence Py3k warning
test_support.import_module('compiler', deprecated=True)
from compiler import transformer, ast
from compiler import compile

class Tests(unittest.TestCase):

    def testMultipleLHS(self):
        """ Test multiple targets on the left hand side. """

        snippets = ['a, b = 1, 2',
                    '(a, b) = 1, 2',
                    '((a, b), c) = (1, 2), 3']

        for s in snippets:
            a = transformer.parse(s)
            self.assertIsInstance(a, ast.Module)
            child1 = a.getChildNodes()[0]
            self.assertIsInstance(child1, ast.Stmt)
            child2 = child1.getChildNodes()[0]
            self.assertIsInstance(child2, ast.Assign)

            # This actually tests the compiler, but it's a way to assure the ast
            # is correct
            c = compile(s, '<string>', 'single')
            vals = {}
            exec c in vals
            assert vals['a'] == 1
            assert vals['b'] == 2

    def testNodesOfPython27(self):
        # Python 2.7 code gets the nodes of Python 2.7: argnames with
        # tuples for tuple parameters, the bases of a class
        func = transformer.parse('def f(a, (b, c), d=1, *e, **f): pass'
                                 ).node.nodes[0]
        self.assertEqual(func.argnames, ['a', ('b', 'c'), 'd', 'e', 'f'])
        self.assertEqual(repr(func),
                         "Function(None, 'f', ['a', ('b', 'c'), 'd', 'e', "
                         "'f'], [Const(1)], 12, None, Stmt([Pass()]))")
        self.assertEqual(len(func.getChildren()), 7)
        func = transformer.parse('def f(): pass').node.nodes[0]
        self.assertEqual(func.argnames, ())
        lam = transformer.parse('lambda x, (y, z): x').node.nodes[0].expr
        self.assertEqual(lam.argnames, ['x', ('y', 'z')])
        self.assertEqual(repr(lam),
                         "Lambda(['x', ('y', 'z')], [], 0, Name('x'))")
        cls = transformer.parse('class C(A, B): pass').node.nodes[0]
        self.assertEqual(repr(cls.bases), "[Name('A'), Name('B')]")
        self.assertEqual(repr(cls),
                         "Class('C', [Name('A'), Name('B')], None, "
                         "Stmt([Pass()]), None)")

    def testNewSyntaxAfterPython27(self):
        # newer syntax goes in children after those of Python 2.7
        func = transformer.parse('def f(a: int, *, b=2) -> str: pass'
                                 ).node.nodes[0]
        self.assertEqual(func.argnames, ['a'])
        self.assertEqual(repr(func.arguments),
                         "[SimpleArg('a', Name('int'))]")
        self.assertEqual(repr(func.kwonlyargs),
                         "[Kwarg(SimpleArg('b', None), Const(2))]")
        self.assertEqual(repr(func.returns), "Name('str')")
        self.assertIn(func.returns, func.getChildNodes())
        lam = transformer.parse('lambda *, x: x').node.nodes[0].expr
        self.assertEqual(lam.argnames, ())
        self.assertEqual(len(lam.kwonlyargs), 1)
        cls = transformer.parse('class C(A, metaclass=M, *b): pass'
                                ).node.nodes[0]
        self.assertEqual(repr(cls.bases),
                         "[Name('A'), Keyword('metaclass', Name('M'))]")
        self.assertEqual(repr(cls.star_args), "Name('b')")

def test_main():
    test_support.run_unittest(Tests)

if __name__ == "__main__":
    test_main()
