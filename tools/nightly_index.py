"""Keep only the nightly's cities in a copy of the site's data/index.json (pages.yml).

    python3 tools/nightly_index.py <index.json> <City,City,...>
"""
import json
import sys

path, keep = sys.argv[1], sys.argv[2].split(',')
index = json.load(open(path, encoding='utf-8'))
index['cities'] = [c for c in index['cities'] if c['id'] in keep]
json.dump(index, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
