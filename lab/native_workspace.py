"""Own temporary, synchronously used host libraries and their build files."""

import _ctypes
import ctypes
import os
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def native_workspace():
    """Yield the build directory and loader. Bindings expire at context exit."""
    unload = _ctypes.FreeLibrary if os.name == 'nt' else _ctypes.dlclose
    with ExitStack() as cleanup:
        root = Path(cleanup.enter_context(TemporaryDirectory()))

        def load(path):
            library = ctypes.CDLL(str(path))
            # ExitStack releases all handles in reverse order before removing files.
            cleanup.callback(unload, library._handle)
            return library

        yield root, load
