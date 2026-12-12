from pathlib import Path
import os

patterns = (
    'revised_paper_1504',
    'conference management toolkit',
)
files = []
roots = [Path(r'C:\Users'), Path(r'C:\Temp'), Path(r'D:\')]

for root in roots:
    if not root.exists():
        continue
    for directory, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d.lower() not in {
            '.git', 'node_modules', '.next', '__pycache__', '.venv', '.venv-eval', 'site-packages'
        }]
        for filename in filenames:
            low = filename.lower()
            if any(p in low for p in patterns) or low.endswith('.tex') or low.endswith('.bib'):
                path = Path(directory) / filename
                try:
                    stat = path.stat()
                    files.append((str(path), stat.st_size, stat.st_mtime))
                except OSError:
                    pass

print(f'COUNT={len(files)}')
for path, size, mtime in sorted(files):
    print(f'{path}|{size}|{mtime}')
