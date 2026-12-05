import sys
from . import main

rc = 1
try:
    main()
    rc = 0
except Exception as e:
    sys.stderr.write('Error: %s\n' % e)
sys.exit(rc)
