from pathlib import Path
import os
import subprocess
import sys

root = Path(__file__).resolve().parent
pdflatex = Path(r'C:\Program Files\MiKTeX\miktex\bin\x64\pdflatex.exe')
tex = root / 'FINAL_REVISED_PAPER.tex'
output = root / 'compile_run.txt'

env = os.environ.copy()
env['MIKTEX_ENABLEINSTALLER'] = '1'
env['MIKTEX_AUTOINSTALL'] = '1'

lines = []
for pass_number in (1, 2):
    try:
        result = subprocess.run(
            [str(pdflatex), '-interaction=nonstopmode', '-halt-on-error', tex.name],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            timeout=600,
        )
        lines.append(f'PASS_{pass_number}_RETURN={result.returncode}')
        lines.append(result.stdout)
        lines.append(result.stderr)
    except Exception as exc:
        lines.append(f'PASS_{pass_number}_ERROR={type(exc).__name__}: {exc}')

output.write_text('\n'.join(lines), encoding='utf-8', errors='replace')
print(output)
print((root / 'FINAL_REVISED_PAPER.pdf').exists())
