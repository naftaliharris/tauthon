
/* Return the full version string. */

#include "Python.h"

#include "patchlevel.h"

/* The language version, then Tauthon's in the brackets of the compiler,
   "[GCC 14.2.0]" or "\n[GCC 14.2.0]", as PyPy has it:
   "2.7.18 (default, Dec 12 2026, 12:00:00) \n[Tauthon 2.8.5 with GCC 14.2.0]" */
const char *
Py_GetVersion(void)
{
	static char version[300];
	const char *compiler = Py_GetCompiler();
	const char *bracket = strchr(compiler, '[');

	if (bracket == NULL)
		PyOS_snprintf(version, sizeof(version),
			      "%.80s (%.80s) [Tauthon %s with %.80s]",
			      PY_VERSION, Py_GetBuildInfo(), TAUTHON_VERSION,
			      compiler);
	else
		PyOS_snprintf(version, sizeof(version),
			      "%.80s (%.80s) %.*s[Tauthon %s with %.80s",
			      PY_VERSION, Py_GetBuildInfo(),
			      (int)(bracket - compiler), compiler,
			      TAUTHON_VERSION, bracket + 1);
	return version;
}
