"""Validate a fresh restore in private storage. Run only after a successful daily vault job."""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backup import DATA, DB, ROOT, exclusive, restic

STATUS = Path('/var/lib/word-dance-vault-status')


def verify(directory: Path):
    source = directory / (ROOT / DB).relative_to('/')
    images = directory / (DATA / 'images').relative_to('/')
    if not source.is_file() or source.resolve() != source or not images.is_dir() or images.resolve() != images:
        raise RuntimeError("Unexpected restore paths")
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as conn:
        if conn.execute('PRAGMA integrity_check').fetchall() != [('ok',)] or conn.execute('PRAGMA foreign_key_check').fetchone():
            raise RuntimeError('Restored database failed consistency checks')
        if not conn.execute("SELECT 1 FROM users WHERE role='admin' AND is_active=1").fetchone():
            raise RuntimeError('Missing site administrator')
        count = 0
        for digest, relative in conn.execute("""
            SELECT i.sha256,i.file_path FROM words w
            LEFT JOIN word_images i ON i.id=w.active_image_id AND i.word_id=w.id AND i.status='active'
            WHERE w.active_image_id IS NOT NULL
        """):
            path = images / (relative or '')
            if not path.is_relative_to(images) or path.resolve() != path or not path.is_file():
                raise RuntimeError('Missing media in restored snapshot')
            with path.open('rb') as handle:
                if hashlib.file_digest(handle, 'sha256').hexdigest() != digest:
                    raise RuntimeError('Corrupt media in restored snapshot')
            count += 1
    print('Restored database integrity, foreign keys and active images OK:', count, flush=True)


def main():
    os.umask(0o077)
    if os.geteuid() or STATUS.is_symlink() or STATUS.stat().st_uid or STATUS.stat().st_mode & 0o022:
        raise RuntimeError('Invalid verification status directory')
    with exclusive(), tempfile.TemporaryDirectory(dir=ROOT, prefix='restore-') as directory:
        restic('restore', 'latest', '--verify', '--target', directory,
               '--include', str(ROOT / DB), '--include', str(DATA / 'images'))
        verify(Path(directory))
        with tempfile.NamedTemporaryFile(mode='w', dir=STATUS, delete=False) as f:
            f.write(datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') + '\n')
            os.fchmod(f.fileno(), 0o644)
        os.replace(f.name, STATUS / 'verified')


if __name__ == '__main__':
    main()
