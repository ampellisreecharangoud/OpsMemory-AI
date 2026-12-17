"""Rebuild only the local HTML from saved history, without network access."""
import json
from pathlib import Path
from report import render

if __name__ == '__main__':
    path = Path(__file__).with_name('cloud.json')
    records = json.loads(path.read_text())
    result = render(records,'Hindsight Cloud')
    path.with_suffix('.html').write_text(result,encoding='utf-8')
    print('Updated cloud.html from',len(records),'incidents.')
