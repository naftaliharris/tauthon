
/* System module interface */

#ifndef Py_SYSMODULE_H
#define Py_SYSMODULE_H
#ifdef __cplusplus
extern "C" {
#endif

PyAPI_FUNC(PyObject *) PySys_GetObject(char *);
/* Extension modules built with Tauthon's headers call PySys_GetObject28(),
   see the end of this file */
PyAPI_FUNC(PyObject *) PySys_GetObject28(char *);
PyAPI_FUNC(int) PySys_SetObject(char *, PyObject *);
PyAPI_FUNC(FILE *) PySys_GetFile(char *, FILE *);
PyAPI_FUNC(void) PySys_SetArgv(int, char **);
PyAPI_FUNC(void) PySys_SetArgvEx(int, char **, int);
PyAPI_FUNC(void) PySys_SetPath(char *);

PyAPI_FUNC(void) PySys_WriteStdout(const char *format, ...)
			Py_GCC_ATTRIBUTE((format(printf, 1, 2)));
PyAPI_FUNC(void) PySys_WriteStderr(const char *format, ...)
			Py_GCC_ATTRIBUTE((format(printf, 1, 2)));

PyAPI_FUNC(void) PySys_ResetWarnOptions(void);
PyAPI_FUNC(void) PySys_AddWarnOption(char *);
PyAPI_FUNC(int) PySys_HasWarnOptions(void);

PyAPI_FUNC(size_t) _PySys_GetSizeOf(PyObject *);

/* Extension modules check the version they run on by Py_GetVersion() or
   the "version", "version_info" or "hexversion" of sys.  Those built for
   Python 2.7 call PySys_GetObject() and Py_GetVersion() under these names
   and see the release of Python 2.7 that Tauthon is compatible with
   (PY_COMPAT27_MICRO_VERSION), so that their checks pass; those built with
   Tauthon's headers call PySys_GetObject28() and Py_GetVersion28(), which
   give Tauthon's own version, as Python code sees it. */
#define PySys_GetObject PySys_GetObject28

#ifdef __cplusplus
}
#endif
#endif /* !Py_SYSMODULE_H */
