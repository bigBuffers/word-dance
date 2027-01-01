"""Bounded, process-local API samples and administrator-only host diagnostics."""
from collections import deque
from datetime import datetime
from math import ceil
import os
from pathlib import Path
import shutil
import threading
import time

from ..config import Settings

VERIFIED = Path('/var/lib/word-dance-vault-status/verified')


def _cpu() -> tuple[int, int]:
    fields = Path('/proc/stat').read_text().splitlines()[0].split()
    ticks = list(map(int, fields[1:9]))
    return sum(ticks), ticks[3] + ticks[4]


def host_stats(cfg: Settings) -> dict:
    result = dict(cpu_percent=None, memory_total=None, memory_used=None, disk_total=None,
                  disk_free=None, db_bytes=None, restore_verified_at=None)
    try:
        total, idle = _cpu()
        time.sleep(0.12)
        end, idle_end = _cpu()
        if end > total:
            percent = 100 * (1 - (idle_end - idle) / (end - total))
            result["cpu_percent"] = round(max(0, min(100, percent)), 1)
        info = {row[0]: int(row[1]) * 1024 for line in Path('/proc/meminfo').read_text().splitlines()
                if (row := line.split()) and row[0] in ('MemTotal:', 'MemAvailable:')}
        result.update(memory_total=info['MemTotal:'], memory_used=info['MemTotal:'] - info['MemAvailable:'])
    except (OSError, ValueError, IndexError, KeyError):
        pass  # Unavailable on a non-Linux development host.
    try:
        disk = shutil.disk_usage(cfg.data_dir)
        result.update(disk_total=disk.total, disk_free=disk.free)
        result['db_bytes'] = cfg.db_path.stat().st_size
        result['db_bytes'] += Path(str(cfg.db_path) + '-wal').stat().st_size
    except OSError:
        pass
    if cfg.data_dir == Path('/var/lib/word-dance'):
        try:
            stamp = VERIFIED.read_text().strip()
            datetime.strptime(stamp, '%Y-%m-%dT%H:%M:%SZ')
            result['restore_verified_at'] = stamp
        except (OSError, ValueError):
            pass
    return result


def _size(*directories: Path) -> int | None:
    def failed(exc):
        raise exc

    total = 0
    try:
        for directory in directories:
            if directory.is_symlink() or not directory.is_dir():
                continue
            for root, _, files in os.walk(directory, onerror=failed, followlinks=False):
                for name in files:
                    item = Path(root, name)
                    if not item.is_symlink():
                        total += item.stat().st_size
    except OSError:
        return None
    return total


class SiteMetrics:
    def __init__(self):
        self._samples: deque[tuple[float, int, int]] = deque(maxlen=4096)
        self._lock = threading.Lock()
        self._sizes_lock = threading.Lock()
        self._expires = 0.0
        self._sizes: dict = {}

    def observe(self, status: int, elapsed_ms: int):
        with self._lock:
            self._samples.append((time.monotonic(), status, elapsed_ms))

    def report(self, cfg: Settings) -> dict:
        cutoff = time.monotonic() - 900
        with self._lock:
            recent = [(code, ms) for at, code, ms in self._samples if at >= cutoff]
        times = sorted(ms for _, ms in recent)
        with self._sizes_lock:
            if time.monotonic() >= self._expires:
                self._sizes = dict(images_bytes=_size(cfg.images_dir),
                                   audio_bytes=_size(cfg.audio_dir, cfg.data_dir / 'personal-audio', cfg.data_dir / 'polly'))
                self._expires = time.monotonic() + 600
            sizes = self._sizes
        return dict(**host_stats(cfg), **sizes, api_requests=len(recent),
                    api_errors=sum(code >= 500 for code, _ in recent),
                    api_p95_ms=times[ceil(len(times) * 0.95) - 1] if times else None)
