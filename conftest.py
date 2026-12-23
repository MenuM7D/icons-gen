"""Repo root on sys.path for the test run.

The tests import the passes that sit beside the package (passes/, engine.py) as well as
iconsgen itself. `pip install -e .` maps only the iconsgen package, so without this a plain
`pytest` from the repo root cannot import them and every test errors at collection.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
