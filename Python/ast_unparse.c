/* Turn an expression back into source text, for the string annotations
   of PEP 563.

   This is Python/ast_unparse.c of CPython 3.7, adapted to Tauthon's AST
   and to str, as Python 2 has no _PyUnicodeWriter.  The text gives the
   same value when it is evaluated without the future features of its
   module, as typing.get_type_hints() does, so unicode strings keep their
   u prefix. */

#include "Python.h"
#include "Python-ast.h"
#include "node.h"
#include "ast.h"
#include <float.h>   /* DBL_MAX_10_EXP */

/* The text grows in an over-allocated str. */
typedef struct {
    PyObject *str;
    Py_ssize_t len;
} writer_t;

/* Forward declarations for recursion via helper functions. */
static PyObject *
expr_as_str(expr_ty e, int level);
static int
append_ast_expr(writer_t *writer, expr_ty e, int level);
static int
append_fstring_values(writer_t *writer, asdl_seq *values);
static int
append_formattedvalue(writer_t *writer, expr_ty e);
static int
append_ast_slice(writer_t *writer, slice_ty slice);

static int
writer_init(writer_t *writer)
{
    writer->len = 0;
    writer->str = PyString_FromStringAndSize(NULL, 64);
    return writer->str ? 0 : -1;
}

static PyObject *
writer_finish(writer_t *writer)
{
    if (_PyString_Resize(&writer->str, writer->len) < 0) {
        return NULL;
    }
    return writer->str;
}

static int
append_text(writer_t *writer, const char *text, Py_ssize_t size)
{
    if (size > PyString_GET_SIZE(writer->str) - writer->len) {
        if (writer->len > PY_SSIZE_T_MAX / 2 - size) {
            PyErr_NoMemory();
            return -1;
        }
        if (_PyString_Resize(&writer->str, 2 * (writer->len + size)) < 0) {
            return -1;
        }
    }
    memcpy(PyString_AS_STRING(writer->str) + writer->len, text, size);
    writer->len += size;
    return 0;
}

static int
append_charp(writer_t *writer, const char *charp)
{
    return append_text(writer, charp, strlen(charp));
}

/* Append a str: an identifier or a repr(). */
static int
append_str(writer_t *writer, PyObject *str)
{
    assert(PyString_Check(str));
    return append_text(writer, PyString_AS_STRING(str),
                       PyString_GET_SIZE(str));
}

#define APPEND_STR_FINISH(str)  do { \
        return append_charp(writer, (str)); \
    } while (0)

#define APPEND_STR(str)  do { \
        if (-1 == append_charp(writer, (str))) { \
            return -1; \
        } \
    } while (0)

#define APPEND_STR_IF(cond, str)  do { \
        if ((cond) && -1 == append_charp(writer, (str))) { \
            return -1; \
        } \
    } while (0)

#define APPEND_STR_IF_NOT_FIRST(str)  do { \
        APPEND_STR_IF(!first, (str)); \
        first = 0; \
    } while (0)

#define APPEND_EXPR(expr, pr)  do { \
        if (-1 == append_ast_expr(writer, (expr), (pr))) { \
            return -1; \
        } \
    } while (0)

#define APPEND(type, value)  do { \
        if (-1 == append_ast_ ## type(writer, (value))) { \
            return -1; \
        } \
    } while (0)

static int
append_repr(writer_t *writer, PyObject *obj)
{
    int ret;
    PyObject *repr;
    repr = PyObject_Repr(obj);
    if (!repr) {
        return -1;
    }
    ret = append_str(writer, repr);
    Py_DECREF(repr);
    return ret;
}

/* Priority levels */

enum {
    PR_TUPLE,
    PR_TEST,            /* 'if'-'else', 'lambda' */
    PR_OR,              /* 'or' */
    PR_AND,             /* 'and' */
    PR_NOT,             /* 'not' */
    PR_CMP,             /* '<', '>', '==', '>=', '<=', '!=',
                           'in', 'not in', 'is', 'is not' */
    PR_EXPR,
    PR_BOR = PR_EXPR,   /* '|' */
    PR_BXOR,            /* '^' */
    PR_BAND,            /* '&' */
    PR_SHIFT,           /* '<<', '>>' */
    PR_ARITH,           /* '+', '-' */
    PR_TERM,            /* '*', '@', '/', '%', '//' */
    PR_FACTOR,          /* unary '+', '-', '~' */
    PR_POWER,           /* '**' */
    PR_AWAIT,           /* 'await' */
    PR_ATOM,
};

static int
append_ast_boolop(writer_t *writer, expr_ty e, int level)
{
    Py_ssize_t i, value_count;
    asdl_seq *values;
    const char *op = (e->v.BoolOp.op == And) ? " and " : " or ";
    int pr = (e->v.BoolOp.op == And) ? PR_AND : PR_OR;

    APPEND_STR_IF(level > pr, "(");

    values = e->v.BoolOp.values;
    value_count = asdl_seq_LEN(values);

    for (i = 0; i < value_count; ++i) {
        APPEND_STR_IF(i > 0, op);
        APPEND_EXPR((expr_ty)asdl_seq_GET(values, i), pr + 1);
    }

    APPEND_STR_IF(level > pr, ")");
    return 0;
}

static int
append_ast_binop(writer_t *writer, expr_ty e, int level)
{
    const char *op;
    int pr;
    int rassoc = 0;  /* is right-associative? */

    switch (e->v.BinOp.op) {
    case Add: op = " + "; pr = PR_ARITH; break;
    case Sub: op = " - "; pr = PR_ARITH; break;
    case Mult: op = " * "; pr = PR_TERM; break;
    case MatMult: op = " @ "; pr = PR_TERM; break;
    case Div: op = " / "; pr = PR_TERM; break;
    case Mod: op = " % "; pr = PR_TERM; break;
    case LShift: op = " << "; pr = PR_SHIFT; break;
    case RShift: op = " >> "; pr = PR_SHIFT; break;
    case BitOr: op = " | "; pr = PR_BOR; break;
    case BitXor: op = " ^ "; pr = PR_BXOR; break;
    case BitAnd: op = " & "; pr = PR_BAND; break;
    case FloorDiv: op = " // "; pr = PR_TERM; break;
    case Pow: op = " ** "; pr = PR_POWER; rassoc = 1; break;
    default:
        PyErr_SetString(PyExc_SystemError,
                        "unknown binary operator");
        return -1;
    }

    APPEND_STR_IF(level > pr, "(");
    APPEND_EXPR(e->v.BinOp.left, pr + rassoc);
    APPEND_STR(op);
    APPEND_EXPR(e->v.BinOp.right, pr + !rassoc);
    APPEND_STR_IF(level > pr, ")");
    return 0;
}

static int
append_ast_unaryop(writer_t *writer, expr_ty e, int level)
{
    const char *op;
    int pr;

    switch (e->v.UnaryOp.op) {
    case Invert: op = "~"; pr = PR_FACTOR; break;
    case Not: op = "not "; pr = PR_NOT; break;
    case UAdd: op = "+"; pr = PR_FACTOR; break;
    case USub: op = "-"; pr = PR_FACTOR; break;
    default:
        PyErr_SetString(PyExc_SystemError,
                        "unknown unary operator");
        return -1;
    }

    APPEND_STR_IF(level > pr, "(");
    APPEND_STR(op);
    APPEND_EXPR(e->v.UnaryOp.operand, pr);
    APPEND_STR_IF(level > pr, ")");
    return 0;
}

/* The parameters of a lambda.  As in Python 2.7, a parameter is a Name
   and a nested one a Tuple, and lambdas have no annotations. */
static int
append_ast_args(writer_t *writer, arguments_ty args)
{
    int first;
    Py_ssize_t i, di, arg_count, default_count;

    first = 1;

    /* positional arguments with defaults */
    arg_count = asdl_seq_LEN(args->args);
    default_count = asdl_seq_LEN(args->defaults);
    for (i = 0; i < arg_count; i++) {
        APPEND_STR_IF_NOT_FIRST(", ");
        APPEND_EXPR((expr_ty)asdl_seq_GET(args->args, i), PR_ATOM);

        di = i - arg_count + default_count;
        if (di >= 0) {
            APPEND_STR("=");
            APPEND_EXPR((expr_ty)asdl_seq_GET(args->defaults, di), PR_TEST);
        }
    }

    /* vararg, or bare '*' if no varargs but keyword-only arguments present */
    if (args->vararg || asdl_seq_LEN(args->kwonlyargs)) {
        APPEND_STR_IF_NOT_FIRST(", ");
        APPEND_STR("*");
        if (args->vararg && -1 == append_str(writer, args->vararg)) {
            return -1;
        }
    }

    /* keyword-only arguments */
    arg_count = asdl_seq_LEN(args->kwonlyargs);
    default_count = asdl_seq_LEN(args->kw_defaults);
    for (i = 0; i < arg_count; i++) {
        APPEND_STR_IF_NOT_FIRST(", ");
        APPEND_EXPR((expr_ty)asdl_seq_GET(args->kwonlyargs, i), PR_ATOM);

        di = i - arg_count + default_count;
        if (di >= 0) {
            expr_ty default_ = (expr_ty)asdl_seq_GET(args->kw_defaults, di);
            if (default_) {
                APPEND_STR("=");
                APPEND_EXPR(default_, PR_TEST);
            }
        }
    }

    /* **kwargs */
    if (args->kwarg) {
        APPEND_STR_IF_NOT_FIRST(", ");
        APPEND_STR("**");
        if (-1 == append_str(writer, args->kwarg)) {
            return -1;
        }
    }

    return 0;
}

static int
append_ast_lambda(writer_t *writer, expr_ty e, int level)
{
    arguments_ty args = e->v.Lambda.args;
    APPEND_STR_IF(level > PR_TEST, "(");
    APPEND_STR(asdl_seq_LEN(args->args) || args->vararg ||
               asdl_seq_LEN(args->kwonlyargs) || args->kwarg ?
               "lambda " : "lambda");
    APPEND(args, args);
    APPEND_STR(": ");
    APPEND_EXPR(e->v.Lambda.body, PR_TEST);
    APPEND_STR_IF(level > PR_TEST, ")");
    return 0;
}

static int
append_ast_ifexp(writer_t *writer, expr_ty e, int level)
{
    APPEND_STR_IF(level > PR_TEST, "(");
    APPEND_EXPR(e->v.IfExp.body, PR_TEST + 1);
    APPEND_STR(" if ");
    APPEND_EXPR(e->v.IfExp.test, PR_TEST + 1);
    APPEND_STR(" else ");
    APPEND_EXPR(e->v.IfExp.orelse, PR_TEST);
    APPEND_STR_IF(level > PR_TEST, ")");
    return 0;
}

static int
append_ast_dict(writer_t *writer, expr_ty e)
{
    Py_ssize_t i, value_count;
    expr_ty key_node;

    APPEND_STR("{");
    value_count = asdl_seq_LEN(e->v.Dict.values);

    for (i = 0; i < value_count; i++) {
        APPEND_STR_IF(i > 0, ", ");
        key_node = (expr_ty)asdl_seq_GET(e->v.Dict.keys, i);
        if (key_node != NULL) {
            APPEND_EXPR(key_node, PR_TEST);
            APPEND_STR(": ");
            APPEND_EXPR((expr_ty)asdl_seq_GET(e->v.Dict.values, i), PR_TEST);
        }
        else {
            APPEND_STR("**");
            APPEND_EXPR((expr_ty)asdl_seq_GET(e->v.Dict.values, i), PR_EXPR);
        }
    }

    APPEND_STR_FINISH("}");
}

static int
append_ast_set(writer_t *writer, expr_ty e)
{
    Py_ssize_t i, elem_count;

    APPEND_STR("{");
    elem_count = asdl_seq_LEN(e->v.Set.elts);
    for (i = 0; i < elem_count; i++) {
        APPEND_STR_IF(i > 0, ", ");
        APPEND_EXPR((expr_ty)asdl_seq_GET(e->v.Set.elts, i), PR_TEST);
    }

    APPEND_STR_FINISH("}");
}

static int
append_ast_list(writer_t *writer, expr_ty e)
{
    Py_ssize_t i, elem_count;

    APPEND_STR("[");
    elem_count = asdl_seq_LEN(e->v.List.elts);
    for (i = 0; i < elem_count; i++) {
        APPEND_STR_IF(i > 0, ", ");
        APPEND_EXPR((expr_ty)asdl_seq_GET(e->v.List.elts, i), PR_TEST);
    }

    APPEND_STR_FINISH("]");
}

static int
append_ast_tuple(writer_t *writer, expr_ty e, int level)
{
    Py_ssize_t i, elem_count;

    elem_count = asdl_seq_LEN(e->v.Tuple.elts);

    if (elem_count == 0) {
        APPEND_STR_FINISH("()");
    }

    APPEND_STR_IF(level > PR_TUPLE, "(");

    for (i = 0; i < elem_count; i++) {
        APPEND_STR_IF(i > 0, ", ");
        APPEND_EXPR((expr_ty)asdl_seq_GET(e->v.Tuple.elts, i), PR_TEST);
    }

    APPEND_STR_IF(elem_count == 1, ",");
    APPEND_STR_IF(level > PR_TUPLE, ")");
    return 0;
}

static int
append_ast_comprehension(writer_t *writer, comprehension_ty gen)
{
    Py_ssize_t i, if_count;

    APPEND_STR(gen->is_async ? " async for " : " for ");
    APPEND_EXPR(gen->target, PR_TUPLE);
    APPEND_STR(" in ");
    APPEND_EXPR(gen->iter, PR_TEST + 1);

    if_count = asdl_seq_LEN(gen->ifs);
    for (i = 0; i < if_count; i++) {
        APPEND_STR(" if ");
        APPEND_EXPR((expr_ty)asdl_seq_GET(gen->ifs, i), PR_TEST + 1);
    }
    return 0;
}

static int
append_ast_comprehensions(writer_t *writer, asdl_seq *comprehensions)
{
    Py_ssize_t i, gen_count;
    gen_count = asdl_seq_LEN(comprehensions);

    for (i = 0; i < gen_count; i++) {
        APPEND(comprehension, (comprehension_ty)asdl_seq_GET(comprehensions, i));
    }

    return 0;
}

static int
append_ast_genexp(writer_t *writer, expr_ty e)
{
    APPEND_STR("(");
    APPEND_EXPR(e->v.GeneratorExp.elt, PR_TEST);
    APPEND(comprehensions, e->v.GeneratorExp.generators);
    APPEND_STR_FINISH(")");
}

static int
append_ast_listcomp(writer_t *writer, expr_ty e)
{
    APPEND_STR("[");
    APPEND_EXPR(e->v.ListComp.elt, PR_TEST);
    APPEND(comprehensions, e->v.ListComp.generators);
    APPEND_STR_FINISH("]");
}

static int
append_ast_setcomp(writer_t *writer, expr_ty e)
{
    APPEND_STR("{");
    APPEND_EXPR(e->v.SetComp.elt, PR_TEST);
    APPEND(comprehensions, e->v.SetComp.generators);
    APPEND_STR_FINISH("}");
}

static int
append_ast_dictcomp(writer_t *writer, expr_ty e)
{
    APPEND_STR("{");
    APPEND_EXPR(e->v.DictComp.key, PR_TEST);
    APPEND_STR(": ");
    APPEND_EXPR(e->v.DictComp.value, PR_TEST);
    APPEND(comprehensions, e->v.DictComp.generators);
    APPEND_STR_FINISH("}");
}

static int
append_ast_compare(writer_t *writer, expr_ty e, int level)
{
    const char *op;
    Py_ssize_t i, comparator_count;
    asdl_seq *comparators;
    asdl_int_seq *ops;

    APPEND_STR_IF(level > PR_CMP, "(");

    comparators = e->v.Compare.comparators;
    ops = e->v.Compare.ops;
    comparator_count = asdl_seq_LEN(comparators);
    assert(comparator_count > 0);
    assert(comparator_count == asdl_seq_LEN(ops));

    APPEND_EXPR(e->v.Compare.left, PR_CMP + 1);

    for (i = 0; i < comparator_count; i++) {
        switch ((cmpop_ty)asdl_seq_GET(ops, i)) {
        case Eq:
            op = " == ";
            break;
        case NotEq:
            op = " != ";
            break;
        case Lt:
            op = " < ";
            break;
        case LtE:
            op = " <= ";
            break;
        case Gt:
            op = " > ";
            break;
        case GtE:
            op = " >= ";
            break;
        case Is:
            op = " is ";
            break;
        case IsNot:
            op = " is not ";
            break;
        case In:
            op = " in ";
            break;
        case NotIn:
            op = " not in ";
            break;
        default:
            PyErr_SetString(PyExc_SystemError,
                            "unexpected comparison kind");
            return -1;
        }

        APPEND_STR(op);
        APPEND_EXPR((expr_ty)asdl_seq_GET(comparators, i), PR_CMP + 1);
    }

    APPEND_STR_IF(level > PR_CMP, ")");
    return 0;
}

static int
append_ast_keyword(writer_t *writer, keyword_ty kw)
{
    if (kw->arg == NULL) {
        APPEND_STR("**");
    }
    else {
        if (-1 == append_str(writer, kw->arg)) {
            return -1;
        }

        APPEND_STR("=");
    }

    APPEND_EXPR(kw->value, PR_TEST);
    return 0;
}

static int
append_ast_call(writer_t *writer, expr_ty e)
{
    int first;
    Py_ssize_t i, arg_count, kw_count;
    expr_ty expr;

    APPEND_EXPR(e->v.Call.func, PR_ATOM);

    arg_count = asdl_seq_LEN(e->v.Call.args);
    kw_count = asdl_seq_LEN(e->v.Call.keywords);
    if (arg_count == 1 && kw_count == 0 &&
        !e->v.Call.starargs && !e->v.Call.kwargs) {
        expr = (expr_ty)asdl_seq_GET(e->v.Call.args, 0);
        if (expr->kind == GeneratorExp_kind) {
            /* Special case: a single generator expression. */
            return append_ast_genexp(writer, expr);
        }
    }

    APPEND_STR("(");

    first = 1;
    for (i = 0; i < arg_count; i++) {
        APPEND_STR_IF_NOT_FIRST(", ");
        APPEND_EXPR((expr_ty)asdl_seq_GET(e->v.Call.args, i), PR_TEST);
    }

    /* The *args and **kwargs of a call that Python 2.7 can write. */
    if (e->v.Call.starargs) {
        APPEND_STR_IF_NOT_FIRST(", ");
        APPEND_STR("*");
        APPEND_EXPR(e->v.Call.starargs, PR_TEST);
    }

    for (i = 0; i < kw_count; i++) {
        APPEND_STR_IF_NOT_FIRST(", ");
        APPEND(keyword, (keyword_ty)asdl_seq_GET(e->v.Call.keywords, i));
    }

    if (e->v.Call.kwargs) {
        APPEND_STR_IF_NOT_FIRST(", ");
        APPEND_STR("**");
        APPEND_EXPR(e->v.Call.kwargs, PR_TEST);
    }

    APPEND_STR_FINISH(")");
}

/* A number.  Python 2 makes "-1" a negative number, which needs the
   parentheses of a unary minus, as in "(-1) ** 2".  Infinities have no
   literal, so they become a literal too large for a float (bpo-32894). */
static int
append_ast_num(writer_t *writer, PyObject *n, int level)
{
    int ret, parens;
    PyObject *repr = PyObject_Repr(n);
    if (!repr) {
        return -1;
    }
    if ((PyFloat_CheckExact(n) && Py_IS_INFINITY(PyFloat_AS_DOUBLE(n))) ||
        PyComplex_CheckExact(n))
    {
        char inf[20];
        PyObject *new_repr;
        PyOS_snprintf(inf, sizeof(inf), "1e%d", DBL_MAX_10_EXP + 1);
        new_repr = PyObject_CallMethod(repr, "replace", "ss", "inf", inf);
        Py_DECREF(repr);
        if (!new_repr) {
            return -1;
        }
        repr = new_repr;
    }
    parens = level > PR_FACTOR && PyString_AS_STRING(repr)[0] == '-';
    ret = (parens && -1 == append_charp(writer, "(")) ||
          -1 == append_str(writer, repr) ||
          (parens && -1 == append_charp(writer, ")")) ? -1 : 0;
    Py_DECREF(repr);
    return ret;
}

/* f-strings.  An f-string of byte strings is written as in CPython, as f
   and the repr() of its text.  One with unicode literal parts, which
   f-strings have with unicode_literals, cannot be written so, as the
   prefixes u and f do not combine, and the escapes that its format specs
   may need cannot be in a replacement field.  It is written as the sum of
   its parts, with the same values in the same order. */

/* Append the literal text of an f-string with its braces doubled. */
static int
append_fstring_text(writer_t *writer, const char *text, Py_ssize_t size)
{
    Py_ssize_t i, start = 0;
    for (i = 0; i < size; i++) {
        if (text[i] == '{' || text[i] == '}') {
            /* the brace, then the same one again with the next part */
            if (-1 == append_text(writer, text + start, i + 1 - start)) {
                return -1;
            }
            start = i;
        }
    }
    return append_text(writer, text + start, size - start);
}

static int
append_fstring_element(writer_t *writer, expr_ty e)
{
    switch (e->kind) {
    case Str_kind:
        assert(PyString_Check(e->v.Str.s));
        return append_fstring_text(writer, PyString_AS_STRING(e->v.Str.s),
                                   PyString_GET_SIZE(e->v.Str.s));
    case JoinedStr_kind:
        return append_fstring_values(writer, e->v.JoinedStr.values);
    case FormattedValue_kind:
        return append_formattedvalue(writer, e);
    default:
        PyErr_SetString(PyExc_SystemError,
                        "unknown expression kind inside f-string");
        return -1;
    }
}

static int
append_fstring_values(writer_t *writer, asdl_seq *values)
{
    Py_ssize_t i, value_count;
    value_count = asdl_seq_LEN(values);
    for (i = 0; i < value_count; ++i) {
        if (-1 == append_fstring_element(writer,
                                         (expr_ty)asdl_seq_GET(values, i))) {
            return -1;
        }
    }
    return 0;
}

static int
append_formattedvalue(writer_t *writer, expr_ty e)
{
    const char *conversion;
    const char *outer_brace = "{";
    /* Grammar allows PR_TUPLE, but use >PR_TEST for adding parenthesis
       around a lambda with ':' */
    PyObject *temp_fv_str = expr_as_str(e->v.FormattedValue.value, PR_TEST + 1);
    if (!temp_fv_str) {
        return -1;
    }
    if (PyString_AS_STRING(temp_fv_str)[0] == '{') {
        /* Expression starts with a brace, split it with a space from the outer
           one. */
        outer_brace = "{ ";
    }
    if (-1 == append_charp(writer, outer_brace)) {
        Py_DECREF(temp_fv_str);
        return -1;
    }
    if (-1 == append_str(writer, temp_fv_str)) {
        Py_DECREF(temp_fv_str);
        return -1;
    }
    Py_DECREF(temp_fv_str);

    if (e->v.FormattedValue.conversion > 0) {
        switch (e->v.FormattedValue.conversion) {
        case 'a':
            conversion = "!a";
            break;
        case 'r':
            conversion = "!r";
            break;
        case 's':
            conversion = "!s";
            break;
        default:
            PyErr_SetString(PyExc_SystemError,
                            "unknown f-value conversion kind");
            return -1;
        }
        APPEND_STR(conversion);
    }
    if (e->v.FormattedValue.format_spec) {
        if (-1 == append_charp(writer, ":") ||
            -1 == append_fstring_element(writer,
                                         e->v.FormattedValue.format_spec))
        {
            return -1;
        }
    }

    APPEND_STR_FINISH("}");
}

/* Whether a literal part of an f-string, in its format specs too, is a
   unicode string, which makes the f-string a unicode string. */
static int
fstring_has_unicode(expr_ty e)
{
    Py_ssize_t i;
    switch (e->kind) {
    case Str_kind:
        return PyUnicode_Check(e->v.Str.s);
    case JoinedStr_kind:
        for (i = 0; i < asdl_seq_LEN(e->v.JoinedStr.values); i++) {
            if (fstring_has_unicode(asdl_seq_GET(e->v.JoinedStr.values, i))) {
                return 1;
            }
        }
        return 0;
    case FormattedValue_kind:
        return e->v.FormattedValue.format_spec &&
               fstring_has_unicode(e->v.FormattedValue.format_spec);
    default:
        return 0;
    }
}

/* A part of an f-string with unicode literal parts, as an expression with
   the same value.  A replacement field becomes u'{0}'.format(value) or
   u'{0:{1}}'.format(value, spec), with the conversion in the argument, as
   `value` for the repr() and as b'%s' % (value,) for the str(), which
   leaves a unicode value as it is. */
static int
append_fstring_unicode(writer_t *writer, expr_ty e)
{
    Py_ssize_t i, count;
    asdl_seq *values;
    expr_ty spec;

    switch (e->kind) {
    case Str_kind:
        return append_repr(writer, e->v.Str.s);
    case JoinedStr_kind:
        /* the sum of its parts, which are evaluated from left to right */
        values = e->v.JoinedStr.values;
        count = asdl_seq_LEN(values);
        if (count == 0) {
            APPEND_STR_FINISH("u''");
        }
        APPEND_STR_IF(count > 1, "(");
        for (i = 0; i < count; i++) {
            APPEND_STR_IF(i > 0, " + ");
            if (-1 == append_fstring_unicode(writer,
                                             asdl_seq_GET(values, i))) {
                return -1;
            }
        }
        APPEND_STR_IF(count > 1, ")");
        return 0;
    case FormattedValue_kind:
        spec = e->v.FormattedValue.format_spec;
        APPEND_STR(spec ? "u'{0:{1}}'.format(" : "u'{0}'.format(");
        switch (e->v.FormattedValue.conversion) {
        case 'a':
        case 'r':
            APPEND_STR("`");
            APPEND_EXPR(e->v.FormattedValue.value, PR_TUPLE);
            APPEND_STR("`");
            break;
        case 's':
            APPEND_STR("b'%s' % (");
            APPEND_EXPR(e->v.FormattedValue.value, PR_TEST);
            APPEND_STR(",)");
            break;
        default:
            if (e->v.FormattedValue.conversion > 0) {
                PyErr_SetString(PyExc_SystemError,
                                "unknown f-value conversion kind");
                return -1;
            }
            APPEND_EXPR(e->v.FormattedValue.value, PR_TEST);
        }
        if (spec) {
            APPEND_STR(", ");
            if (-1 == append_fstring_unicode(writer, spec)) {
                return -1;
            }
        }
        APPEND_STR_FINISH(")");
    default:
        PyErr_SetString(PyExc_SystemError,
                        "unknown expression kind inside f-string");
        return -1;
    }
}

static int
append_joinedstr(writer_t *writer, expr_ty e)
{
    int result = -1;
    writer_t text_writer;
    PyObject *text;

    if (fstring_has_unicode(e)) {
        return append_fstring_unicode(writer, e);
    }
    /* Build the text separately to wrap it in the quotes of its repr(). */
    if (-1 == writer_init(&text_writer)) {
        return -1;
    }
    if (-1 == append_fstring_values(&text_writer, e->v.JoinedStr.values)) {
        Py_XDECREF(text_writer.str);
        return -1;
    }
    text = writer_finish(&text_writer);
    if (!text) {
        return -1;
    }
    if (-1 != append_charp(writer, "f") &&
        -1 != append_repr(writer, text))
    {
        result = 0;
    }
    Py_DECREF(text);
    return result;
}

static int
append_ast_attribute(writer_t *writer, expr_ty e)
{
    const char *period;
    APPEND_EXPR(e->v.Attribute.value, PR_ATOM);

    /* Special case: integers require a space for attribute access to be
       unambiguous.  Floats and complex numbers don't but work with it, too. */
    if (e->v.Attribute.value->kind == Num_kind) {
        period = " .";
    }
    else {
        period = ".";
    }
    APPEND_STR(period);

    return append_str(writer, e->v.Attribute.attr);
}

static int
append_ast_simple_slice(writer_t *writer, slice_ty slice)
{
    if (slice->v.Slice.lower) {
        APPEND_EXPR(slice->v.Slice.lower, PR_TEST);
    }

    APPEND_STR(":");

    if (slice->v.Slice.upper) {
        APPEND_EXPR(slice->v.Slice.upper, PR_TEST);
    }

    if (slice->v.Slice.step) {
        APPEND_STR(":");
        APPEND_EXPR(slice->v.Slice.step, PR_TEST);
    }
    return 0;
}

static int
append_ast_ext_slice(writer_t *writer, slice_ty slice)
{
    Py_ssize_t i, dims_count;
    dims_count = asdl_seq_LEN(slice->v.ExtSlice.dims);
    for (i = 0; i < dims_count; i++) {
        APPEND_STR_IF(i > 0, ", ");
        APPEND(slice, (slice_ty)asdl_seq_GET(slice->v.ExtSlice.dims, i));
    }
    APPEND_STR_IF(dims_count == 1, ",");
    return 0;
}

static int
append_ast_index_slice(writer_t *writer, slice_ty slice)
{
    int level = PR_TUPLE;
    expr_ty value = slice->v.Index.value;
    if (value->kind == Tuple_kind) {
        Py_ssize_t i;
        for (i = 0; i < asdl_seq_LEN(value->v.Tuple.elts); i++) {
            expr_ty element = asdl_seq_GET(value->v.Tuple.elts, i);
            if (element->kind == Starred_kind) {
                ++level;
                break;
            }
        }
    }
    APPEND_EXPR(value, level);
    return 0;
}

static int
append_ast_slice(writer_t *writer, slice_ty slice)
{
    switch (slice->kind) {
    case Ellipsis_kind:
        APPEND_STR_FINISH("...");
    case Slice_kind:
        return append_ast_simple_slice(writer, slice);
    case ExtSlice_kind:
        return append_ast_ext_slice(writer, slice);
    case Index_kind:
        return append_ast_index_slice(writer, slice);
    default:
        PyErr_SetString(PyExc_SystemError,
                        "unexpected slice kind");
        return -1;
    }
}

static int
append_ast_subscript(writer_t *writer, expr_ty e)
{
    APPEND_EXPR(e->v.Subscript.value, PR_ATOM);
    APPEND_STR("[");
    APPEND(slice, e->v.Subscript.slice);
    APPEND_STR_FINISH("]");
}

static int
append_ast_starred(writer_t *writer, expr_ty e)
{
    APPEND_STR("*");
    APPEND_EXPR(e->v.Starred.value, PR_EXPR);
    return 0;
}

static int
append_ast_yield(writer_t *writer, expr_ty e)
{
    if (!e->v.Yield.value) {
        APPEND_STR_FINISH("(yield)");
    }

    APPEND_STR("(yield ");
    APPEND_EXPR(e->v.Yield.value, PR_TEST);
    APPEND_STR_FINISH(")");
}

static int
append_ast_yield_from(writer_t *writer, expr_ty e)
{
    APPEND_STR("(yield from ");
    APPEND_EXPR(e->v.YieldFrom.value, PR_TEST);
    APPEND_STR_FINISH(")");
}

static int
append_ast_await(writer_t *writer, expr_ty e, int level)
{
    APPEND_STR_IF(level > PR_AWAIT, "(");
    APPEND_STR("await ");
    APPEND_EXPR(e->v.Await.value, PR_ATOM);
    APPEND_STR_IF(level > PR_AWAIT, ")");
    return 0;
}

static int
append_ast_repr(writer_t *writer, expr_ty e)
{
    APPEND_STR("`");
    APPEND_EXPR(e->v.Repr.value, PR_TUPLE);
    APPEND_STR_FINISH("`");
}

static int
append_ast_expr(writer_t *writer, expr_ty e, int level)
{
    switch (e->kind) {
    case BoolOp_kind:
        return append_ast_boolop(writer, e, level);
    case BinOp_kind:
        return append_ast_binop(writer, e, level);
    case UnaryOp_kind:
        return append_ast_unaryop(writer, e, level);
    case Lambda_kind:
        return append_ast_lambda(writer, e, level);
    case IfExp_kind:
        return append_ast_ifexp(writer, e, level);
    case Dict_kind:
        return append_ast_dict(writer, e);
    case Set_kind:
        return append_ast_set(writer, e);
    case GeneratorExp_kind:
        return append_ast_genexp(writer, e);
    case ListComp_kind:
        return append_ast_listcomp(writer, e);
    case SetComp_kind:
        return append_ast_setcomp(writer, e);
    case DictComp_kind:
        return append_ast_dictcomp(writer, e);
    case Yield_kind:
        return append_ast_yield(writer, e);
    case YieldFrom_kind:
        return append_ast_yield_from(writer, e);
    case Await_kind:
        return append_ast_await(writer, e, level);
    case Compare_kind:
        return append_ast_compare(writer, e, level);
    case Call_kind:
        return append_ast_call(writer, e);
    case Repr_kind:
        return append_ast_repr(writer, e);
    case Num_kind:
        return append_ast_num(writer, e->v.Num.n, level);
    case Str_kind:
        return append_repr(writer, e->v.Str.s);
    case JoinedStr_kind:
        return append_joinedstr(writer, e);
    case FormattedValue_kind:
        return append_formattedvalue(writer, e);
    /* The following exprs can be assignment targets. */
    case Attribute_kind:
        return append_ast_attribute(writer, e);
    case Subscript_kind:
        return append_ast_subscript(writer, e);
    case Starred_kind:
        return append_ast_starred(writer, e);
    case Name_kind:
        return append_str(writer, e->v.Name.id);
    case List_kind:
        return append_ast_list(writer, e);
    case Tuple_kind:
        return append_ast_tuple(writer, e, level);
    default:
        PyErr_SetString(PyExc_SystemError,
                        "unknown expression kind");
        return -1;
    }
}

static PyObject *
expr_as_str(expr_ty e, int level)
{
    writer_t writer;
    if (-1 == writer_init(&writer)) {
        return NULL;
    }
    if (-1 == append_ast_expr(&writer, e, level)) {
        Py_XDECREF(writer.str);
        return NULL;
    }
    return writer_finish(&writer);
}

PyObject *
_PyAST_ExprAsString(expr_ty e)
{
    return expr_as_str(e, PR_TEST);
}
