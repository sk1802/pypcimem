# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2026 Sumit Kumar

"""Allow running pypcimem as a module: python -m pypcimem"""

import sys
from pypcimem.cli import main

if __name__ == '__main__':
    sys.exit(main())
