#!/usr/bin/env python3
"""Check the exact R56 source vintage and regenerate its factual code projection.

Inputs are obtained by the reviewer from the versioned Zenodo records. No source
workbook, form text or primary publication is redistributed here. The PFAL
availability flags describe populated archived cells, not absent measurement.
The Jupyter predicates are literal extraction-form labels, not semantic judgments.
The projection hash includes source row/form identifiers and withdrawal blocks.
This checks deterministic source transcription, not independent human coding.
Run with Python 3 (not -O) and openpyxl 3.x.
"""
import argparse
import csv
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

PINS = {
    'PFAL': {'doi': '10.5281/zenodo.23452909', 'file': 'PFAL_meta_analysis_dataset.xlsx',
             'sha256': '34d78d9cb7363ef7ddea3ef4617ff40366b82bc9a9d2a4566b5ccef452cfcad8',
             'projection': 'a319ffb8b4b73ed03e9fb10cda1e1d60dfe3b2633883a49af09afa861d69edeb',
             'rows': 689, 'blocks': 125, 'fields': ['energy', 'water']},
    'Jupyter': {'doi': '10.5281/zenodo.15226809', 'file': 'data_extraction_forms.zip',
                'sha256': 'acd38b17c40f7ada37d2b00dfb17be3b74836f643b4dd0d396122a7480d9ff04',
                'projection': '02c5cf979e0e9c51ab599df8387368530d48dc0acaab02da49b6af93329563a0',
                'rows': 146, 'blocks': 146, 'fields': ['A', 'B', 'C']},
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def canonical_hash(rows):
    value = json.dumps(sorted(rows, key=lambda x: x['unit_id']), sort_keys=True,
                       ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(value).hexdigest()

def pfal(path):
    import openpyxl
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        it = iter(book['Treatments'].values)
        header = next(it)
        cols = {c: header.index(c) for c in ('Study No.', 'In analysis', 'Energy use (kWh kg⁻¹)', 'Water use (L kg⁻¹)')}
        rows = []
        for i, row in enumerate(it, 2):
            if row[cols['In analysis']] != 'Yes':
                continue
            group = row[cols['Study No.']]
            require(type(group) is int, f'Invalid study number at row {i}')
            flags = {}
            for field, column in [('energy', 'Energy use (kWh kg⁻¹)'), ('water', 'Water use (L kg⁻¹)')]:
                v = row[cols[column]]
                require(v is None or type(v) in (int, float), f'Unexpected cell type: row {i}, {column}')
                flags[field] = str(int(v is not None))
            rows.append({'unit_id': str(i), 'block_id': str(group),
                         'source_locator': f'Treatments row {i}; Study No. {group}', **flags})
        return rows
    finally:
        book.close()

QUESTIONS = {'A': 'Was the research done with an industry collaborator?',
             'B': 'What type of solution has been proposed?',
             'C': 'How do developers provide access to their solutions?'}

def get_response(lines, question):
    hits = [i for i, line in enumerate(lines) if re.fullmatch(r'\s*#{1,6}\s+' + re.escape(question) + r'\s*', line, re.IGNORECASE)]
    require(len(hits) == 1, f'Expected one heading: {question}; found {len(hits)}')
    first = hits[0] + 1
    last = next((i for i in range(first, len(lines)) if re.match(r'^\s*(#{1,6}\s|---\s*$)', lines[i])), len(lines))
    value = ' '.join(line.strip() for line in lines[first:last] if line.strip())
    require(bool(value), f'Empty response: {question}')
    return value

def jupyter(path):
    rows, responses = [], {}
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, 'Corrupt source ZIP')
        names = sorted(n for n in z.namelist() if n.startswith('data_extraction_forms/') and n.lower().endswith('.md'))
        require(len(names) == len(set(names)), 'Duplicate form names')
        for name in names:
            lines = z.read(name).decode('utf-8-sig').splitlines()
            raw = {f: get_response(lines, q) for f, q in QUESTIONS.items()}
            a, b, c = (raw[f].casefold() for f in 'ABC')
            rows.append({'unit_id': name, 'block_id': name, 'source_locator': name,
                         'A': '1' if a == 'yes' else '0' if a == 'no' else '?',
                         'B': str(int(b == 'developed solution')), 'C': str(int(c == 'tool'))})
            responses[name] = raw
    return rows, responses

def compare_register(name, rows, raw, root):
    def read(p):
        with p.open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))
    ref = read(root/name/'reference.csv')
    blocks = read(root/name/'blocks.csv')
    g = {r['unit_id']: r['block_id'] for r in blocks}
    require(len(g) == len(blocks) == len(ref), f'{name}: reference/block count mismatch')
    frozen = {r['unit_id']: r for r in ref}
    require(set(frozen) == set(g) == {r['unit_id'] for r in rows}, f'{name}: source identities differ')
    checks = 0
    for row in rows:
        u = row['unit_id']
        require(row['block_id'] == g[u], f'{name}: block differs at {u}')
        require(row['source_locator'] == frozen[u]['source_locator'], f'{name}: locator differs at {u}')
        for f in PINS[name]['fields']:
            require(row[f] == frozen[u][f], f'{name}: code differs at {u}, {f}')
            if raw is not None:
                require(raw[u][f] == frozen[u][f+'_response'], f'{name}: literal response differs at {u}, {f}')
            checks += 1
    return checks

def audit(source_dir, register_root=None):
    out = {}
    for name, p in PINS.items():
        src = source_dir / p['file']
        require(digest(src) == p['sha256'], f'{name}: source SHA-256 differs; do not substitute another version')
        if name == 'PFAL':
            rows, raw = pfal(src), None
        else:
            rows, raw = jupyter(src)
        groups = len({r['block_id'] for r in rows})
        require(len(rows) == len({r['unit_id'] for r in rows}) == p['rows'], f'{name}: unexpected source count')
        require(groups == p['blocks'], f'{name}: unexpected block count')
        ph = canonical_hash(rows)
        require(ph == p['projection'], f'{name}: canonical projection differs')
        stats = {'source_doi': p['doi'], 'source_sha256': p['sha256'], 'projection_sha256': ph,
                 'rows': len(rows), 'blocks': groups, 'field_codes': len(rows)*len(p['fields']),
                 'code_counts': {f: dict(sorted(Counter(r[f] for r in rows).items())) for f in p['fields']},
                 'status': 'PASS_EXACT_FROZEN_PROJECTION'}
        if register_root is not None:
            stats['row_level_comparison_codes'] = compare_register(name, rows, raw, register_root)
            stats['source_locator_comparisons'] = len(rows)
            stats['block_identity_comparisons'] = len(rows)
            stats['literal_response_comparisons'] = len(rows)*len(p['fields']) if raw is not None else 0
        out[name] = stats
    return out

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True, help='Folder with two exact source files from the cited Zenodo records')
    parser.add_argument('--register-root', type=Path, help='Optional extracted private R55 inputs directory for row-wise comparison')
    parser.add_argument('--out', type=Path, help='Optional JSON summary; no input rows or form text are emitted')
    args = parser.parse_args()
    result = audit(args.sources, args.register_root)
    s = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
    if args.out:
        args.out.write_text(s, encoding='utf-8')
    print(s, end='')
