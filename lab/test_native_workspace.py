"""Exercise native-library cleanup even while Python retains its bindings."""

import os
import subprocess
from contextlib import nullcontext

import pytest

from native_workspace import native_workspace


@pytest.mark.parametrize('bad_library', [False, True])
def test_workspace_removes_loaded_library(bad_library):
    failure = pytest.raises(RuntimeError, match='interrupted setup') if bad_library else nullcontext()
    with failure, native_workspace() as (root, load):
        source = root / 'sample.c'
        source.write_text(
            '#ifdef _WIN32\n__declspec(dllexport)\n#endif\n'
            'int answer(void) { return 42; }\n', encoding='ascii',
        )
        path = root / ('sample.dll' if os.name == 'nt' else 'sample.so')
        subprocess.run([
            os.environ.get('XR_CC', 'gcc'), '-shared', '-fPIC',
            str(source), '-o', str(path),
        ], check=True)
        first = load(path)
        second = load(path)
        assert first.answer() == second.answer() == 42
        if bad_library:
            invalid = root / 'invalid.dll'
            invalid.write_bytes(b'Invalid native library')
            with pytest.raises(OSError):
                load(invalid)
            raise RuntimeError('interrupted setup')

    assert first is not second
    assert not root.exists()
