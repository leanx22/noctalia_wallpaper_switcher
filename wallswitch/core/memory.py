import ctypes
import ctypes.util

M_MMAP_THRESHOLD = -3  # glibc mallopt parameter


def tune_malloc(threshold: int = 1 << 20) -> bool:
    """Force big allocations (image decode buffers) through mmap so they are returned to the OS
    when freed, instead of staying in malloc arenas. glibc only; no-op elsewhere."""
    try:
        libc = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6")
        return bool(libc.mallopt(M_MMAP_THRESHOLD, threshold))
    except (OSError, AttributeError):
        return False
