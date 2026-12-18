/* _cryptmodule.c - by Steve Majewski
 */

#include "Python.h"
#ifdef HAVE_CRYPT_H
/* libxcrypt declares crypt() here (bpo-32635); only this module needs it,
   as in CPython 3.9 */
#include <crypt.h>
#endif

#include <sys/types.h>

#ifdef __VMS
#include <openssl/des.h>
#endif

/* Module crypt */

#ifdef WITH_LIBXCRYPT_COPY
/* crypt_ra() of the copy of libxcrypt in Modules/_crypt, for the hashing
   methods that the C library lacks */
extern char *crypt_ra(const char *phrase, const char *setting,
                      void **data, int *size);

/* Whether the C library computed the method of SALT: for a method it does
   not know it gives NULL or a failure token starting with '*', and one that
   knows only DES takes the "$6" of "$6$..." or the "_J" of "_J9.." for a DES
   salt. */
static int
crypt_knows(const char *salt, const char *result)
{
    const char *end;

    if (result == NULL || result[0] == '*')
        return 0;
    if (salt[0] == '$' && (end = strchr(salt + 1, '$')) != NULL)
        return strncmp(result, salt, end + 1 - salt) == 0;
    if (salt[0] == '_')         /* BSDi extended DES */
        return strlen(result) == 20 && strncmp(result, salt, 9) == 0;
    return 1;
}
#endif


static PyObject *crypt_crypt(PyObject *self, PyObject *args)
{
    char *word, *salt, *result;
#ifndef __VMS
    extern char * crypt(const char *, const char *);
#endif

    if (!PyArg_ParseTuple(args, "ss:crypt", &word, &salt)) {
        return NULL;
    }
    result = crypt(word, salt);
#ifdef WITH_LIBXCRYPT_COPY
    if (!crypt_knows(salt, result)) {
        /* The copy decides, as libxcrypt's crypt() does on glibc systems:
           its hash, or the failure token "*0" ("*1" for a salt starting
           with "*0") for a salt it does not know or a method that needs
           more memory than there is.  The C library would give None or,
           with musl, a DES hash of the first two characters. */
        void *data = NULL;
        int size = 0;
        char *other = crypt_ra(word, salt, &data, &size);
        PyObject *res;

        if (other == NULL)
            other = salt[0] == '*' && salt[1] == '0' ? "*1" : "*0";
        res = PyString_FromString(other);
        free(data);
        return res;
    }
#endif
    /* On some platforms (AtheOS) crypt returns NULL for an invalid
       salt. Return None in that case. XXX Maybe raise an exception?  */
    return Py_BuildValue("s", result);

}

PyDoc_STRVAR(crypt_crypt__doc__,
"crypt(word, salt) -> string\n\
word will usually be a user's password. salt is a 2-character string\n\
which will be used to select one of 4096 variations of DES. The characters\n\
in salt must be either \".\", \"/\", or an alphanumeric character. Returns\n\
the hashed password as a string, which will be composed of characters from\n\
the same alphabet as the salt.");


#ifdef WITH_LIBXCRYPT_COPY
/* _system_knows(salt): whether the C library has the method of SALT
   itself; crypt.py makes new hashes with such a method */
static PyObject *crypt_system_knows(PyObject *self, PyObject *args)
{
    char *salt;

    if (!PyArg_ParseTuple(args, "s:_system_knows", &salt))
        return NULL;
    return PyBool_FromLong(crypt_knows(salt, crypt("", salt)));
}
#endif

static PyMethodDef crypt_methods[] = {
    {"crypt",           crypt_crypt, METH_VARARGS, crypt_crypt__doc__},
#ifdef WITH_LIBXCRYPT_COPY
    {"_system_knows",   crypt_system_knows, METH_VARARGS, NULL},
#endif
    {NULL,              NULL}           /* sentinel */
};

PyMODINIT_FUNC
init_crypt(void)
{
    Py_InitModule("_crypt", crypt_methods);
}
