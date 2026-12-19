#ifndef Py_FILEUTILS_H
#define Py_FILEUTILS_H

#ifdef __cplusplus
extern "C" {
#endif

PyAPI_FUNC(int) _Py_get_inheritable(int fd);

PyAPI_FUNC(int) _Py_set_inheritable(int fd, int inheritable,
                                    int *atomic_flag_works);

PyAPI_FUNC(int) _Py_set_inheritable_async_safe(int fd, int inheritable,
                                               int *atomic_flag_works);

PyAPI_FUNC(Py_ssize_t) _Py_write_noraise(int fd, const void *buf,
                                         size_t count);

PyAPI_FUNC(void) _Py_closerange(int first, int last);

#ifdef __cplusplus
}
#endif

#endif /* !Py_FILEUTILS_H */
