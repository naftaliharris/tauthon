/* config.h for the copy of libxcrypt that the crypt module uses where the
   C library lacks a hashing method.  libxcrypt's own configure writes this
   file and needs Perl; Tauthon's configure already answers the questions in
   pyconfig.h, and the compiler answers the rest.  These are only the macros
   that the sources in lib/ use. */

#include "pyconfig.h"

#include <assert.h>
#include <limits.h>             /* glibc: sys/cdefs.h with __THROW */

#define ENABLE_FAILURE_TOKENS 1
#define ENABLE_OBSOLETE_API 0
#define ENABLE_OBSOLETE_API_ENOSYS 0

#ifdef WORDS_BIGENDIAN
#define ENDIANNESS_IS_BIG 1
#else
#define ENDIANNESS_IS_LITTLE 1
#endif

#ifdef __THROW
#define HAVE_SYS_CDEFS_THROW 1
#endif
#ifdef static_assert
#define HAVE_STATIC_ASSERT_IN_ASSERT_H 1
#endif
#define HAVE__STATIC_ASSERT 1
#if defined(__STDC_VERSION__) && __STDC_VERSION__ >= 201112L
#define HAVE_MAX_ALIGN_T 1
#endif
#define alignas(n) _Alignas(n)
#define alignof(thing) _Alignof(thing)
