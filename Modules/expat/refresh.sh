#!/usr/bin/env bash
#
# Use this script to update libexpat

set -e
set -o pipefail

# Update this when updating to a new version after verifying that the changes
# the update brings in are good.
expected_libexpat_tag="R_2_11_0"
expected_libexpat_version="2.11.0"
expected_libexpat_sha256="b3e3fcbb629e4d357a9cc0af5b146b85959bcf1cefe87e529d2c0a9234be737f"

cd "$(dirname "${BASH_SOURCE[0]}")"

# Step 1: download and copy files
curl --silent --show-error --location "https://github.com/libexpat/libexpat/releases/download/${expected_libexpat_tag}/expat-${expected_libexpat_version}.tar.gz" > libexpat.tar.gz
echo "${expected_libexpat_sha256} libexpat.tar.gz" | sha256sum --check

# Step 2: Pull files from the libexpat distribution

tar -xzvf libexpat.tar.gz "expat-${expected_libexpat_version}/COPYING" --strip-components 2

lib_files=(
  ascii.h
  asciitab.h
  entities.h
  expat.h
  expat_external.h
  fallthrough.h
  hash_table.h
  iasciitab.h
  internal.h
  latin1tab.h
  memory_sanitizer.h
  nametab.h
  siphash.h
  utf8tab.h
  winconfig.h
  xcs.c
  xcs.h
  xmlparse.c
  xmlrole.c
  xmlrole.h
  xmltok.c
  xmltok.h
  xmltok_impl.c
  xmltok_impl.h
  xmltok_ns.c
)
for f in "${lib_files[@]}"; do
  tar -xzvf libexpat.tar.gz "expat-${expected_libexpat_version}/lib/${f}" --strip-components 2
done
rm libexpat.tar.gz

# Step 3: Add the namespacing include to expat_external.h
sed -i 's/#  define Expat_External_INCLUDED 1/&\n\/* Namespace external symbols to allow multiple libexpat version to\n   co-exist. \*\/\n#include "pyexpatns.h"/' expat_external.h

if ! grep -q '#include "pyexpatns\.h"' expat_external.h; then
  echo "
Error: namespacing include not found in expat_external.h;
This may be due to source changes and will require updating this script" >&2
  exit 1
fi

# Step 4: Skip the Windows rand_s entropy path in xmlparse.c when
# XML_POOR_ENTROPY is set.
sed -z -i 's|#if defined(_WIN32)\n#  include "random_rand_s\.h"\n#endif /\* defined(_WIN32) \*/|#if defined(_WIN32) \&\& ! defined(XML_POOR_ENTROPY)\n#  include "random_rand_s.h"\n#endif /* defined(_WIN32) \&\& ! defined(XML_POOR_ENTROPY) */|' xmlparse.c
sed -z -i 's|#  ifdef _WIN32\n  if (writeRandomBytes_rand_s|#  if defined(_WIN32) \&\& ! defined(XML_POOR_ENTROPY)\n  if (writeRandomBytes_rand_s|' xmlparse.c

if ! grep -q '#if defined(_WIN32) && ! defined(XML_POOR_ENTROPY)' xmlparse.c; then
  echo "
Error: rand_s gate not patched in xmlparse.c;
This may be due to source changes and will require updating this script" >&2
  exit 1
fi

# Step 5: Give GCC before 4.5, which takes no message, a plain deprecated
# attribute.
sed -z -i 's@#  if defined(__clang__) || defined(__GNUC__)\n#    define XML_ATTR_DEPRECATED(message)@#  if defined(__clang__)                                                       \\\n      || (defined(__GNUC__)                                                    \\\n          \&\& ((__GNUC__ > 4) || (__GNUC__ == 4 \&\& __GNUC_MINOR__ >= 5)))\n#    define XML_ATTR_DEPRECATED(message)@' expat_external.h
sed -z -i 's@#  elif defined(_MSC_VER)\n#    define XML_ATTR_DEPRECATED(message) __declspec@#  elif defined(__GNUC__)\n/* GCC before 4.5 takes no message */\n#    define XML_ATTR_DEPRECATED(message) __attribute__((__deprecated__))\n&@' expat_external.h

if ! grep -q 'GCC before 4.5 takes no message' expat_external.h; then
  echo "
Error: GCC 4 deprecated attribute not patched in expat_external.h;
This may be due to source changes and will require updating this script" >&2
  exit 1
fi

echo '
Updated! next steps:
- Verify all is okay:
    git diff
    git status
'
