from pathlib import Path
import os
import re
import time
import zipfile

filename_pattern = re.compile(r'(evaluation[_-]?(?:data|samples|suite|transcripts)|eval[_-]?(?:data|suite|samples)|50[-_ ]?samples|wer[_-]?results?|rouge[_-]?(?:results|scores?|comparison)|precision[_-]?at[_-]?10|caption[_-]?ratings?|reference[_-]?summar|summ(?:ary)?[_-]?(?:raw|summary|eval)|graph[123].*(?:wer|rouge|caption))', re.I)
text_pattern = re.compile(r'(Precision@10|ROUGE-Lsum|reference summary|reference_summary|factual consistency|caption rating|WER results)', re.I)
extensions = {'.csv', '.json', '.jsonl', '.txt', '.xlsx', '.ipynb', '.md'}
excluded_dirs = {
    '.git', '.venv', '.venv-eval', 'node_modules', '.next', '__pycache__',
    'site-packages', 'windows', 'windows.old', 'system32', 'syswow64',
    'winsxs', 'assembly', 'oraclejdk-26',
}

roots = [Path('C:/')]
if Path('D:/').exists():
    roots.append(Path('D:/'))

candidates = []
for root in roots:
    for directory, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name.lower() not in excluded_dirs]
        for filename in filenames:
            path = Path(directory) / filename
            suffix = path.suffix.lower()
            filename_match = filename_pattern.search(filename)
            text_match = False
            if suffix in extensions:
                try:
                    if suffix == '.xlsx':
                        with zipfile.ZipFile(path, 'r') as archive:
                            for member in archive.namelist():
                                if member.endswith('.xml'):
                                    data = archive.read(member)
                                    if text_pattern.search(data.decode('utf-8', errors='ignore')):
                                        text_match = True
                                        break
                    elif suffix in {'.csv', '.json', '.jsonl', '.txt', '.md', '.ipynb'}:
                        if path.stat().st_size <= 100 * 1024 * 1024:
                            with open(path, 'r', encoding='utf-8', errors='ignore') as handle:
                                text_match = bool(text_pattern.search(handle.read(1000000)))
                except (OSError, zipfile.BadZipFile):
                    pass
            if filename_match or text_match:
                try:
                    stat = path.stat()
                    candidates.append((str(path), stat.st_size, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(stat.st_mtime))))
                except OSError:
                    pass

print(f'CANDIDATE_COUNT={len(candidates)}')
for path, size, modified in sorted(set(candidates)):
    print(f'{path}|{size}|{modified}')
