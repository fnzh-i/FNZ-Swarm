"""Optional scoped Markdown retrieval. No persistent writes or synchronization."""
from pathlib import Path


def search(project_dir, query, enabled=False, max_files=40, max_bytes=65536, limit=5):
    if not enabled:
        return {'enabled': False, 'results': [], 'read_bytes': 0}
    if not query.strip() or not 1 <= max_files <= 100 or not 1 <= max_bytes <= 262144 or not 1 <= limit <= 10:
        raise ValueError('bounded nonempty query required')
    root = Path(project_dir)
    if root.is_symlink() or not root.is_dir():
        return {'enabled': True, 'available': False, 'results': [], 'read_bytes': 0}
    root = root.resolve()
    terms = query.casefold().split()
    results, total, count, truncated = [], 0, 0, False
    clipped_files = []
    # Explicit project path only; caller must not pass an entire knowledge source.
    # Limit enumerated files, not merely matching files. Do not follow symlinks.
    import os
    for directory, folders, files in os.walk(root, followlinks=False):
        folders[:] = sorted(d for d in folders if not d.startswith('.') and not (Path(directory)/d).is_symlink())
        for name in sorted(files):
            if not name.endswith('.md'):
                continue
            p = Path(directory)/name
            if p.is_symlink():
                continue
            if count >= max_files or total >= max_bytes:
                truncated = True
                break
            count += 1
            with p.open('rb') as stream:
                content = stream.read(min(16384, max_bytes-total))
                if os.fstat(stream.fileno()).st_size > len(content):
                    clipped_files.append(str(p.relative_to(root)))
            total += len(content)
            lines = content.decode('utf-8', errors='replace').splitlines()
            for n, line in enumerate(lines, 1):
                score = sum(t in line.casefold() for t in terms)
                if score:
                    results.append({'path': str(p.relative_to(root)), 'line': n,
                                    'text': line[:400], 'score': score})
        if truncated:
            break
    results.sort(key=lambda r: (-r['score'], r['path'], r['line']))
    return {'enabled': True, 'available': True, 'results': results[:limit],
            'read_bytes': total, 'files_scanned': count, 'bounded_scan': True,
            'truncated': truncated or bool(clipped_files), 'clipped_files': clipped_files,
            'authority': 'evidence-only'}
