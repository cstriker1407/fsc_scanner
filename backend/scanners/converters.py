"""Convert Intel HEX and Motorola S-Record firmware to raw binary for scanning."""
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


HEX_EXTENSIONS = {'.hex'}
SREC_EXTENSIONS = {'.srec', '.mot', '.s19', '.s28', '.s37'}


def convert_to_bin(firmware_path: str) -> Optional[str]:
    """Convert .hex or .srec/.mot to a temporary raw .bin file.
    Returns the temp file path, or None if conversion fails or not applicable.
    Caller is responsible for deleting the temp file when done.
    """
    suffix = Path(firmware_path).suffix.lower()

    if suffix in HEX_EXTENSIONS:
        fmt = 'ihex'
    elif suffix in SREC_EXTENSIONS:
        fmt = 'srec'
    else:
        return None

    tmp = tempfile.NamedTemporaryFile(suffix='.bin', delete=False)
    tmp.close()
    tmp_path = tmp.name

    # Try objcopy first (from binutils, already in Docker image)
    try:
        r = subprocess.run(
            ['objcopy', '-I', fmt, '-O', 'binary', firmware_path, tmp_path],
            capture_output=True, text=True, timeout=60,
        )
        if r.returncode == 0 and Path(tmp_path).stat().st_size > 0:
            return tmp_path
    except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
        pass

    # Fallback: intelhex Python package (optional)
    if suffix in HEX_EXTENSIONS:
        try:
            from intelhex import IntelHex  # type: ignore
            ih = IntelHex()
            ih.loadfile(firmware_path, format='hex')
            ih.tofile(tmp_path, format='bin')
            if Path(tmp_path).stat().st_size > 0:
                return tmp_path
        except Exception:
            pass

    # Conversion failed — clean up
    try:
        Path(tmp_path).unlink()
    except Exception:
        pass
    return None
