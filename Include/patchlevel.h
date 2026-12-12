/* Newfangled version identification scheme.

   This scheme was added in Python 1.5.2b2; before that time, only PATCHLEVEL
   was available.  To test for presence of the scheme, test for
   defined(PY_MAJOR_VERSION).

   When the major or minor version of Tauthon changes, the m4 macro
   TAUTHON_VERSION (major.minor) in configure.ac must also be changed.

   There is also (independent) API version information in modsupport.h.
*/

/* Values for PY_RELEASE_LEVEL */
#define PY_RELEASE_LEVEL_ALPHA	0xA
#define PY_RELEASE_LEVEL_BETA	0xB
#define PY_RELEASE_LEVEL_GAMMA	0xC     /* For release candidates */
#define PY_RELEASE_LEVEL_FINAL	0xF	/* Serial should be 0 here */
					/* Higher for patch releases */

/* Version parsed out into numeric values */
/*--start constants--*/
#define PY_MAJOR_VERSION	2
#define PY_MINOR_VERSION	8
#define PY_MICRO_VERSION	5
#define PY_RELEASE_LEVEL	PY_RELEASE_LEVEL_FINAL
#define PY_RELEASE_SERIAL	0

/* Version as a string */
#define PY_VERSION      	"2.8.5+"
/*--end constants--*/

/* The release of Python 2.7 that Tauthon is compatible with: compared with
   a 2.x version other than Tauthon's own, sys.version_info compares as this
   release, so that version checks written for Python 2.7 accept Tauthon. */
#define PY_COMPAT27_MICRO_VERSION	18

/* Tauthon's own version: sys.implementation.version, and the version that
   names Tauthon's installation (lib/tauthon2.8, tauthon28.dll ...) */
#define TAUTHON_MAJOR_VERSION	2
#define TAUTHON_MINOR_VERSION	8
#define TAUTHON_MICRO_VERSION	5
#define TAUTHON_RELEASE_LEVEL	PY_RELEASE_LEVEL_FINAL
#define TAUTHON_RELEASE_SERIAL	0
#define TAUTHON_VERSION		"2.8.5+"

/* Subversion Revision number of this file (not of the repository). Empty
   since Mercurial migration. */
#define PY_PATCHLEVEL_REVISION  ""

/* Version as a single 4-byte hex number, e.g. 0x010502B2 == 1.5.2b2.
   Use this for numeric comparisons, e.g. #if PY_VERSION_HEX >= ... */
#define PY_VERSION_HEX ((PY_MAJOR_VERSION << 24) | \
			(PY_MINOR_VERSION << 16) | \
			(PY_MICRO_VERSION <<  8) | \
			(PY_RELEASE_LEVEL <<  4) | \
			(PY_RELEASE_SERIAL << 0))

/* Tauthon's version in the same format, e.g. #if TAUTHON_VERSION_HEX >= ... */
#define TAUTHON_VERSION_HEX ((TAUTHON_MAJOR_VERSION << 24) | \
			     (TAUTHON_MINOR_VERSION << 16) | \
			     (TAUTHON_MICRO_VERSION <<  8) | \
			     (TAUTHON_RELEASE_LEVEL <<  4) | \
			     (TAUTHON_RELEASE_SERIAL << 0))
