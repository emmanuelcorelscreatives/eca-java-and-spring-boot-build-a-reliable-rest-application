#!/usr/bin/env python3
"""Static material integrity checks only. Never imports/runs a lab or starts services."""
import ast
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parent


def run():
    source = (ROOT/'scripts/postgres/restore_lab.py').read_text()
    tree = ast.parse(source)
    functions = {node.name: node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    segments = {name: ast.get_source_segment(source, node) for name, node in functions.items()}
    requirements = {
        'exact_link': ['r.id=', 'r.requested_quantity=', 'k.customer_id=r.customer_id', 'k.request_key', "== '1'"],
        'retained_B0': ['row in after[table]', "'flyway_schema_history'", "'constraints'", "'sequence_settings'"],
        'snapshot': ['jsonb_agg(row_data ORDER BY', 'pg_get_constraintdef', 'indexdef', 'increment_by'],
        'tool': ["'STARTED'", "'TIMED_OUT_NO_SUCCESS_PROOF'", "'EXIT_NONZERO'", "'OS_ERROR_NO_SUCCESS_PROOF'", "'database_role'"],
        'exchange': ["'sensitive_echo'", "row.get('status')", "'http-observations.jsonl'"],
        'runtime': ["label+'-stub'", 'health(origin, label, stub)', "alice.login"],
        'health': ['origin,anon', "('liveness',0)", "('readiness',1)"],
    }
    for name, tokens in requirements.items():
        for token in tokens:
            assert token in segments[name], (name, token)
    assert segments['runtime'].index('health(origin') < segments['runtime'].index('alice.login')
    assert segments['tool'].index("record()") < segments['tool'].index('subprocess.run')
    for token in ('--single-transaction', '--exit-on-error', 'target_flyway_validation_no_migration',
                  'failure_readbacks', 'unresolved_writes', "retained_B0(b0, final)"):
        assert token in source, token
    assert 'shell=True' not in source
    literals = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    assert '--clean' not in literals and '--create' not in literals
    # No execution of helper functions: guards/SQL/HTTP/tool receipts require future real validation.
    count = 0
    for path in sorted((ROOT/'scripts').rglob('*.py')):
        ast.parse(path.read_text(), filename=str(path))
        count += 1
    ledger = json.loads((ROOT/'docs/download-map.json').read_text())
    for row in ledger['originals']:
        file = REPO/row['path']
        assert file.is_file() and file.stat().st_size == row['bytes']
        assert hashlib.sha256(file.read_bytes()).hexdigest() == row['sha256'], row['path']
    for group in ledger['successors']:
        for relative, digest in group['file_pins'].items():
            assert hashlib.sha256((REPO/relative).read_bytes()).hexdigest() == digest, relative
    docs = [REPO/'README.md', ROOT/'README.md', *(ROOT/'docs').glob('*.md'),
            *sorted((REPO/'modules').glob('0[89]/lessons/*/README.md'))]
    links = 0
    for path in docs:
        for target in re.findall(r'\]\(([^)]+)\)', path.read_text()):
            if '://' in target or target.startswith('#'):
                continue
            assert (path.parent/target.split('#')[0]).exists(), (path, target)
            links += 1
    print(json.dumps({'status': 'STATIC_ONLY_PASS', 'python_files_parsed': count,
                      'originals_hashed': len(ledger['originals']), 'relative_links_checked': links,
                      'assertion_contracts': len(requirements), 'database_http_tool_runtime': 'NOT_RUN'}))


if __name__ == '__main__':
    run()
