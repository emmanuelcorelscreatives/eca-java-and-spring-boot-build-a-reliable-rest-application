#!/usr/bin/env python3
"""One owned run: unique databases, real app suites, and offline regression detection.
No existing database is reset/dropped. Does not start/stop a caller-managed cluster.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('evidence', type=Path, help='new private evidence directory (must not exist)')
args = parser.parse_args()
if sys.flags.optimize or os.environ.get('INVENTORY_PG_VERIFY') != 'private-socket':
    sys.exit('Requires assertions and explicit INVENTORY_PG_VERIFY=private-socket')
socket = Path(os.environ['INVENTORY_PG_SOCKET'])
if not socket.is_absolute() or socket.name != '.s.PGSQL.5432' or not stat.S_ISSOCK(socket.stat().st_mode):
    sys.exit('Requires a real, absolute private PostgreSQL Unix socket filename')
if args.evidence.exists():
    sys.exit('Evidence directory already exists; preserve it and choose a unique run')
evidence = args.evidence.resolve()
evidence.mkdir(mode=0o700, parents=False)
if shutil.disk_usage(evidence).free < 1024**3:
    sys.exit('Insufficient free disk for bounded tests')
if Path('/proc/meminfo').exists():
    available = int(next(row.split()[1] for row in Path('/proc/meminfo').read_text().splitlines()
                         if row.startswith('MemAvailable:')))
    if available < 1024**2:
        sys.exit('Less than 1GiB available memory; do not start test JVMs')
env = {k: v for k, v in os.environ.items() if not k.startswith(('PG', 'SPRING_', 'SERVER_', 'LAB_', 'INVENTORY_TEST_'))}
env.update(PGHOST=str(socket.parent), PGPORT='5432', PGUSER='learner', PGCONNECT_TIMEOUT='5',
           PGOPTIONS='-c statement_timeout=5000 -c lock_timeout=3000',
           INVENTORY_PG_VERIFY='private-socket', INVENTORY_PG_SOCKET=str(socket),
           TMPDIR=str(evidence))
# Atomically reserved run directory and unpredictable names. No database name can be supplied.
run_id = 'course18_' + secrets.token_hex(8)
databases = {label: run_id + '_' + label for label in ('prior', 'clean', 'reliability')}
ledger = {'run_id': run_id, 'root': str(ROOT), 'socket': str(socket), 'databases': databases,
          'status': 'STARTED', 'created': [], 'steps': []}
ledger_path = evidence / 'suite.json'
def checkpoint():
    ledger_path.write_text(json.dumps(ledger, indent=2) + '\n')
checkpoint()

def sql(query):
    result = subprocess.run(['psql', '-X', '-w', '-At', '-v', 'ON_ERROR_STOP=1', '-d', 'postgres', '-c', query],
                            env=env, text=True, capture_output=True, timeout=10)
    with (evidence / 'admission-sql.log').open('a') as log:
        log.write(query + '\n' + result.stdout + result.stderr + '\n')
    result.check_returncode()
    return result.stdout.strip()


def run(command, label, *, cwd=ROOT, timeout=300, expected=0):
    started = time.monotonic()
    with (evidence / (label + '.log')).open('w') as out:
        process = subprocess.Popen([str(x) for x in command], cwd=cwd, env=env,
                                   stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            status = process.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)
            ledger['steps'].append({'label': label, 'status': 'INTERRUPTED_OR_TIMEOUT'})
            checkpoint()
            raise
    ledger['steps'].append({'label': label, 'exit': status, 'seconds': round(time.monotonic()-started, 3)})
    checkpoint()
    if (expected == 0 and status != 0) or (expected == 'nonzero' and status == 0):
        raise AssertionError(f'{label}: unexpected exit {status}; preserve {evidence}')
    return status


def junit(directory):
    files = sorted(directory.glob('TEST-*.xml'))
    assert files, 'Missing actual JUnit XML'
    totals = {name: 0 for name in ('tests', 'failures', 'errors', 'skipped')}
    for file in files:
        suite = ET.parse(file).getroot()
        for name in totals:
            totals[name] += int(suite.attrib.get(name, 0))
    return totals


try:
    assert sql('SHOW listen_addresses') == ''
    assert sql('SELECT inet_server_addr() IS NULL') == 't'
    assert sql("SELECT current_user = 'learner'") == 't'
    # No concurrent producer in this private cluster; caller must own it, not infer
    # ownership from this SQL alone. Active connections cause HOLD, never cancellation.
    assert sql("SELECT count(*) FROM pg_stat_activity WHERE pid<>pg_backend_pid() AND backend_type='client backend'") == '0'
    for label, database in databases.items():
        assert re.fullmatch(r'course18_[a-f0-9]{16}_(prior|clean|reliability)', database)
        assert sql(f"SELECT count(*) FROM pg_database WHERE datname='{database}'") == '0'
        run(['createdb', database], 'create-' + label, timeout=15)
        ledger['created'].append(database)
        checkpoint()
    env.update(INVENTORY_TEST_PRIOR_DB=databases['prior'], INVENTORY_TEST_CLEAN_DB=databases['clean'],
               INVENTORY_TEST_RELIABILITY_DB=databases['reliability'])
    run([ROOT / 'mvnw', '-B', '-ntp', '-Ppostgres', 'clean', 'verify'], 'maven-postgres')
    reports = evidence / 'junit-postgres'
    shutil.copytree(ROOT / 'target/surefire-reports', reports)
    totals = junit(reports)
    assert totals['tests'] == 18 and all(totals[n] == 0 for n in ('failures', 'errors', 'skipped')), totals
    ledger['junit'] = totals
    jar = ROOT / 'target/inventory-service-0.1.0-SNAPSHOT.jar'
    ledger['jar_sha256'] = hashlib.sha256(jar.read_bytes()).hexdigest()
    checkpoint()
    for script, label in [('verify.py', 'persistence'), ('reliability.py', 'reliability'), ('security_lab.py', 'security')]:
        run([sys.executable, '-B', ROOT / 'scripts/postgres' / script, evidence / label], label, timeout=260)
    # Defensive negative control: ONLY the standalone owner-policy unit tests run
    # against this mutated private COPY. Never start an application or connect DB.
    control = evidence / 'authorization-negative-control'
    shutil.copytree(ROOT, control, ignore=shutil.ignore_patterns('target', '.git', 'inventory-pg-*', '__pycache__', 'evidence'))
    source = control / 'src/postgres/java/com/example/inventory/security/CallerIdentity.java'
    original = source.read_text()
    needle = 'if (!operator && !caller.getName().equals(owner))'
    assert original.count(needle) == 1
    # Fail closed too broadly: valid customers are incorrectly denied.
    source.write_text(original.replace(needle, 'if (!operator)'))
    run([control / 'mvnw', '-B', '-ntp', '-Ppostgres', '-Dtest=OwnerBoundaryTest', 'test'],
        'authorization-negative-control', cwd=control, expected='nonzero')
    negative = junit(control / 'target/surefire-reports')
    assert negative == {'tests': 5, 'failures': 1, 'errors': 0, 'skipped': 0}, negative
    assert 'authenticatedOwnerMayReadOwnReservation' in (control / 'target/surefire-reports/com.example.inventory.security.OwnerBoundaryTest.txt').read_text()
    shutil.copytree(control / 'target/surefire-reports', evidence / 'junit-negative-control')
    # Restore the same private copy and prove the exact five policy checks return green.
    source.write_text(original)
    run([control / 'mvnw', '-B', '-ntp', '-Ppostgres', '-Dtest=OwnerBoundaryTest', 'test'],
        'authorization-restored-control', cwd=control)
    assert junit(control / 'target/surefire-reports') == {'tests': 5, 'failures': 0, 'errors': 0, 'skipped': 0}
    shutil.copytree(control / 'target/surefire-reports', evidence / 'junit-restored-control')
    ledger['negative_control'] = negative
    ledger['status'] = 'PASS'
    print('PASS:18 JUnit checks, real persistence/reliability/session HTTP, offline policy red5/1 then green5/0')
except BaseException as error:
    ledger['status'] = 'FAILED_OR_INTERRUPTED'
    ledger['failure_type'] = type(error).__name__
    raise
finally:
    # Never reset/drop any DB; owned test data and failed logs remain for inspection.
    checkpoint()
    print(f'Run receipt: {ledger_path}; databases retained, caller manages own cluster shutdown')
