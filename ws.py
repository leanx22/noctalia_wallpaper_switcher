#!/usr/bin/env python3
"""
Wrapper for wallswitch to maintain backward compatibility.
"""
import sys
from wallswitch.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
