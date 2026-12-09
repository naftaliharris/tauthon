
/* Return the full version string. */

#include "Python.h"

#include "patchlevel.h"

const char *
Py_GetVersion28(void)
{
	static char version[250];
	PyOS_snprintf(version, sizeof(version), "%.80s (%.80s) %.80s",
		      PY_VERSION, Py_GetBuildInfo(), Py_GetCompiler());
	return version;
}

/* For extension modules built for Python 2.7 (see the end of sysmodule.h):
   the same with the release of Python 2.7 that Tauthon is compatible
   with */
#undef Py_GetVersion
const char *
Py_GetVersion(void)
{
	static char version[250];
	PyOS_snprintf(version, sizeof(version), "%.80s (%.80s) %.80s",
		      "2.7." Py_STRINGIFY(PY_COMPAT27_MICRO_VERSION),
		      Py_GetBuildInfo(), Py_GetCompiler());
	return version;
}
