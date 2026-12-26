"""Keeps compiled code in step with the source.

Numba reuses compiled code from disk, but only notices a change in the file a function is written in, not in the files
it calls. So each version of the source gets a folder of its own, named after a fingerprint of every file here.
"""
import hashlib
import os
import sys
from pathlib import Path

_folder = Path(__file__).parent
SOURCE = hashlib.sha256(b"".join(f.name.encode() + f.read_bytes().replace(b"\r\n", b"\n")
                                 for f in sorted(_folder.glob("*.py")))).hexdigest()[:16]
os.environ["NUMBA_CACHE_DIR"] = str(_folder / "__pycache__" / f"compiled-{SOURCE}")
if "numba" in sys.modules:
    sys.modules["numba"].config.CACHE_DIR = os.environ["NUMBA_CACHE_DIR"]
