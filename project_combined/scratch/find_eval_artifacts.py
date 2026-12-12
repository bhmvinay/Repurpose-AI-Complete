from pathlib import Path
import os
import re
import time

pattern = re.compile(r'(evaluation[_-]?(?:data|samples|suite|transcripts)|eval[_-]?(?:data|suite|samples)|50[-_ ]?samples|wer[_-]?results?|rouge[_-]?(?:results|scores?|comparison)|precision[_-]?at[_-]?10|caption[_-]?ratings?|reference[_-]?summar|summ[__-]?raw|graph[123].*(?:wer|rouge|caption))', re.I)
extensions = {'.csv', '.json', '.jsonl', '.txt', '.xlsx', '.ipynb', '.pkl', '.md'}
roots = [
    Path.home() / 'Downloads',
    Path.home() / 'Documents',
    Path.home() / 'Desktop',
    Path('C:/Users'),
    Path('C:/Colab'),
    Path('D:/Colab'),
    Path('C:/Drive'),
    Path('D:/Drive'),
]
excluded = {'.venv', '.venv-eval', 'node_modules', '.next', '.git', '__pycache__'}
found = []

for root in roots:
    if not root.exists():
        continue
    for directory, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name.lower() not in excluded]
        for filename in filenames:
            path = Path(directory) / filename
            if pattern.search(filename):
                try:
                    stat = path.stat()
                    found.append((str(path), stat.st_size, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(stat.st_mtime))))
                except OSError:
                    pass

print(f'CANDIDATE_COUNT={len(found)}')
for path, size, modified in sorted(found):
    print(f'{path}|{size}|{modified}')
