#ifndef Py_AST_H
#define Py_AST_H
#ifdef __cplusplus
extern "C" {
#endif

PyAPI_FUNC(mod_ty) PyAST_FromNode(const node *, PyCompilerFlags *flags,
				  const char *, PyArena *);

PyAPI_FUNC(mod_ty) PyAST_FromUnicodeNode(const node *, PyCompilerFlags *flags,
				  const char *, PyArena *);

/* _PyAST_ExprAsString is defined in ast_unparse.c */
PyAPI_FUNC(PyObject *) _PyAST_ExprAsString(expr_ty e);

#ifdef __cplusplus
}
#endif
#endif /* !Py_AST_H */
