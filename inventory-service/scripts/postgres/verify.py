#!/usr/bin/env python3
"""Fresh migration, two packaged app lifetimes, and real insert rollback.

Requires a newly created empty inventory_clean database on a disposable,
TCP-disabled private PostgreSQL cluster. Never creates/drops a database.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
SQL = Path(__file__).resolve().parent
DATABASE = os.environ.get('INVENTORY_TEST_CLEAN_DB', 'inventory_clean')
if not re.fullmatch(r'[a-z][a-z0-9_]{0,62}', DATABASE):
    sys.exit('Invalid private test database name')
JAR = ROOT / 'target/inventory-service-0.1.0-SNAPSHOT.jar'
SOCKET = Path(os.environ['INVENTORY_PG_SOCKET'])
if (os.environ.get('INVENTORY_PG_VERIFY') != 'private-socket'
        or not SOCKET.is_absolute() or SOCKET.name != '.s.PGSQL.5432'
        or not stat.S_ISSOCK(SOCKET.stat().st_mode)):
    sys.exit('Requires explicit private-socket opt-in and an absolute PostgreSQL socket filename')
if len(sys.argv) != 2 or Path(sys.argv[1]).exists():
    sys.exit('Usage: verify.py NEW_EVIDENCE_DIRECTORY')
EVIDENCE = Path(sys.argv[1]).resolve()
EVIDENCE.mkdir(mode=0o700)
JAVA = str(Path(os.environ['JAVA_HOME']) / 'bin/java') if 'JAVA_HOME' in os.environ else 'java'
# Do not inherit a remote libpq target, user, options, or service configuration.
PG_ENV = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
PG_ENV.update(PGCONNECT_TIMEOUT='5', PGOPTIONS='-c statement_timeout=5000 -c lock_timeout=3000')
APP_ENV = {k: v for k, v in os.environ.items()
           if not k.startswith(('SPRING_', 'SERVER_', 'INVENTORY_PG_', 'MANAGEMENT_'))}
APP_ENV.update(INVENTORY_PG_SOCKET=str(SOCKET), INVENTORY_PG_DATABASE='inventory_clean',
               INVENTORY_PG_USER='learner', TMPDIR=str(EVIDENCE))
CLIENT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def sql(query=None, fixture=None):
    arg = ['-f', str(SQL / fixture)] if fixture else ['-c', query]
    result = subprocess.run(['psql', '-X', '-w', '-At', '-v', 'ON_ERROR_STOP=1',
                             '-h', str(SOCKET.parent), '-p', '5432', '-U', 'learner',
                             '-d', DATABASE, *arg], env=PG_ENV,
                            capture_output=True, text=True, timeout=10)
    with (EVIDENCE / 'sql.log').open('a') as log:
        log.write(f'{fixture or query}\n{result.stdout}{result.stderr}\n')
    result.check_returncode()
    return result.stdout.strip()


def http(origin, path, status, payload=None):
    req = urllib.request.Request(origin + path, data=payload,
                                 headers={'Accept': 'application/json', 'Content-Type': 'application/json'})
    try:
        response = CLIENT.open(req, timeout=6)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        body = json.load(response)
        headers = response.headers
        with (EVIDENCE / 'http.jsonl').open('a') as log:
            print(json.dumps({'method': req.get_method(), 'path': path,
                              'status': response.status, 'location': headers.get('Location'), 'body': body}), file=log)
        assert response.status == status, (path, response.status, body)
        return body, headers


@contextmanager
def app(label, *options, extra_env=None):
    log_path = EVIDENCE / f'{label}.log'
    with log_path.open('wb') as out:
        process = subprocess.Popen([JAVA, f'-Djava.io.tmpdir={EVIDENCE}', '-jar', str(JAR),
                                    '--spring.profiles.active=postgres', '--server.port=0',
                                    '--server.address=127.0.0.1', *options], cwd=ROOT, env=APP_ENV | {'INVENTORY_PG_DATABASE': DATABASE} | (extra_env or {}),
                                   stdout=out, stderr=out)
    try:
        end = time.monotonic() + 100
        while time.monotonic() < end:
            assert process.poll() is None, f'{label} exited; inspect {log_path}'
            output = log_path.read_text(errors='replace')
            port = re.search(r'Tomcat started on port (\d+)', output)
            if port and 'Started InventoryApplication' in output:
                yield f'http://127.0.0.1:{port.group(1)}'
                return
            time.sleep(.2)
        raise TimeoutError(f'{label} startup timed out; inspect {log_path}')
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=12)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        print(f'{label}: stopped own app PID {process.pid}, exit {process.returncode}', flush=True)


def history():
    return sql("SELECT string_agg(version, ',' ORDER BY installed_rank) FROM flyway_schema_history WHERE success")


def state():
    return sql("""SELECT available_quantity || ':' || version || ':' ||
        (SELECT count(*) FROM reservation) || ':' || (SELECT count(*) FROM audit_event)
        FROM inventory_item WHERE sku='PEN-01'""")


if __name__ == '__main__':
    if not JAR.is_file() or sys.flags.optimize:
        sys.exit('Build the postgres-enabled jar first and run Python without -O')
    assert sql('SHOW listen_addresses') == ''
    assert sql('SELECT inet_server_addr() IS NULL') == 't'
    assert sql("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'") == '0'
    with app('fresh') as origin:
        assert history() == '1,2,3,4'
        assert sql("SELECT to_regclass('audit_event') IS NOT NULL") == 't'
        sql(fixture='fresh-fixture.sql')
        assert state() == '10:0:0:0'
        rows, _ = http(origin, '/api/inventory', 200)
        assert len(rows) == 20 and rows[0] == {'sku': 'PEN-01', 'available': 10}
        assert rows[-1] == {'sku': 'FIX-19', 'available': 2}
        assert all(set(row) == {'sku', 'available'} for row in rows)
        assert sql('SELECT count(*) FROM inventory_item') == '25'
        for payload, status, code in [(b'{', 400, 'INVALID_REQUEST'),
                (b'{"sku":"PEN-01","quantity":0}', 400, 'VALIDATION_FAILED'),
                (b'{"sku":"MISSING","quantity":1}', 404, 'NOT_FOUND'),
                (b'{"sku":"PEN-01","quantity":11}', 409, 'INSUFFICIENT_STOCK')]:
            assert http(origin, '/api/reservations', status, payload)[0]['code'] == code
        assert state() == '10:0:0:0'
        created, headers = http(origin, '/api/reservations', 201, b'{"sku":"PEN-01","quantity":3}')
        location = headers['Location']
        assert created == {'id': 1, 'sku': 'PEN-01', 'quantity': 3}
        assert location == '/api/reservations/1'
        assert http(origin, location, 200)[0] == created
        assert state() == '7:1:1:1'
        assert sql("SELECT event_type || ':' || reservation_id FROM audit_event") == 'CREATED:1'
        print('PASS fresh V1+V2+V3+V4, bounded projection (20/25), REST contract and atomic first commit', flush=True)
    with app('restarted') as origin:
        assert history() == '1,2,3,4'
        assert http(origin, location, 200)[0] == created
        assert http(origin, '/api/inventory/PEN-01', 200)[0] == {'sku': 'PEN-01', 'available': 7}
        assert state() == '7:1:1:1'
        print('PASS process restart preserved stock/reservation/audit; no new history or reset', flush=True)
        sql(fixture='reject-insert.sql')
        try:
            failure, _ = http(origin, '/api/reservations', 500, b'{"sku":"PEN-01","quantity":1}')
            assert 'P2019' not in json.dumps(failure) and 'lab forced' not in json.dumps(failure)
            assert state() == '7:1:1:1'
            assert 'lab forced reservation insert failure after stock flush' in (EVIDENCE / 'restarted.log').read_text(errors='replace')
            assert http(origin, location, 200)[0] == created
        finally:
            sql(fixture='remove-fault.sql')
        # PostgreSQL sequences are not transactional; do not expect the failed ID to be reused.
        recovered, _ = http(origin, '/api/reservations', 201, b'{"sku":"PEN-01","quantity":1}')
        assert recovered['id'] > created['id']
        assert state() == '6:2:2:2'
        print('PASS real insert fault saw flushed stock 6; committed stock/version/counts remained 7:1:1:1; clean retry 6:2:2:2', flush=True)
