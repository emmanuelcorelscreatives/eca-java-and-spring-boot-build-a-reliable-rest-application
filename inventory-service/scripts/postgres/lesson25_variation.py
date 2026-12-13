#!/usr/bin/env python3
"""Lesson25 only: two qty3 intents against stock5, then winner replay/conflict.

Opt-in real runtime; never called by the default or unified suite. Requires an
already created NEW empty database on a newly owned socket-only lab cluster.
Importing this module does not import the runtime harness or create evidence.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import stat
import sys
import threading
import time

SKU = 'PESS'  # Constant accepted by the existing narrow state/lock helpers.
QUANTITY = 3
EXPECTED_STATE = '2:1:1:1:1'


def preflight_inputs(environ, uid):
    if uid == 0:
        raise ValueError('Run as an ordinary learner, not root')
    if sys.flags.optimize:
        raise ValueError('Run without Python -O')
    if environ.get('INVENTORY_PG_VERIFY') != 'private-socket':
        raise ValueError('Explicit private-socket opt-in required')
    if environ.get('INVENTORY_L25_NEW_OWNED_CLUSTER') != 'confirmed':
        raise ValueError('First confirm new cluster ownership/no live producer/resources per worksheet')
    name = environ.get('INVENTORY_TEST_RELIABILITY_DB', '')
    if not re.fullmatch(r'course18_l25_[0-9a-f]{16}', name):
        raise ValueError('Use a NEW generated course18_l25_<16hex> database; no default')
    socket = Path(environ.get('INVENTORY_PG_SOCKET', ''))
    if not socket.is_absolute() or socket.name != '.s.PGSQL.5432':
        raise ValueError('Absolute private PostgreSQL socket FILE required')
    if not stat.S_ISSOCK(socket.stat().st_mode):
        raise ValueError('Not a socket')
    parent = socket.parent.stat()
    if socket.stat().st_uid != uid or parent.st_uid != uid or parent.st_mode & 0o077:
        raise ValueError('Socket and owner-only directory must be owned by learner')
    if any(environ.get(k) for k in ('SPRING_PROFILES_ACTIVE', 'INVENTORY_DEPENDENCY_URL')):
        raise ValueError('Remove unrelated application overrides before this bounded run')
    return name


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', help='NEW nonexistent private evidence directory')
    args = parser.parse_args()
    name = preflight_inputs(os.environ, os.getuid())
    evidence = Path(args.evidence).resolve()
    if evidence.exists():
        parser.error('Evidence path already exists; preserve it')
    # The existing helper deliberately accepts exactly one evidence argv and
    # creates it. Only import AFTER the input guards; no import on --help.
    import reliability as ref
    lab = ref.lab
    assert lab.DATABASE == name and lab.JAR.is_file()
    assert lab.sql('SHOW listen_addresses') == ''
    assert lab.sql('SELECT inet_server_addr() IS NULL') == 't'
    assert lab.sql('SELECT current_user') == 'learner'
    assert lab.sql("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()") == 'learner'
    assert lab.sql("SELECT count(*) FROM pg_stat_activity WHERE backend_type='client backend' AND pid<>pg_backend_pid()") == '0'
    assert lab.sql("SELECT count(*) FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog','information_schema')") == '0'
    memory = Path('/proc/meminfo').read_text()
    assert int(re.search(r'^MemAvailable:\s+(\d+)', memory, re.M)[1]) >= 1024 * 1024
    import shutil
    assert shutil.disk_usage(evidence).free >= 1024 ** 3
    print('GUARDS PASS: new empty owned-name DB, Unix transport, no other clients, resource bounds', flush=True)
    with ThreadingHTTPServer(('127.0.0.1', 0), ref.Dependency) as downstream:
        downstream.guard = threading.Lock()
        downstream.mode, downstream.calls = 'ready', 0
        worker = threading.Thread(target=downstream.serve_forever, daemon=True)
        worker.start()
        try:
            with lab.app('lesson25-variation', '--inventory.lock-mode=pessimistic',
                         '--inventory.lock-timeout-ms=3000',
                         f'--inventory.dependency-url=http://127.0.0.1:{downstream.server_port}/ready') as origin:
                assert lab.history() == '1,2,3,4'
                lab.sql("INSERT INTO inventory_item(sku,available_quantity) VALUES ('PESS',5)")
                lab.http(origin, '/api/inventory/PESS', 200)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    with ref.hold_stock(SKU):
                        keys = ['lesson25-a', 'lesson25-b']
                        pending = [pool.submit(ref.reserve, origin, SKU, QUANTITY, key) for key in keys]
                        deadline = time.monotonic() + 1.5
                        while True:
                            count = int(lab.sql("SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND wait_event_type='Lock' AND lower(query) LIKE 'select%inventory_item%for %'"))
                            if count == 2:
                                break
                            if time.monotonic() >= deadline:
                                raise TimeoutError('Two locking SELECT waiters not observed; keep incomplete result')
                            time.sleep(.02)
                    results = [f.result(timeout=9) for f in pending]
                assert sorted(r[0] for r in results) == [201, 409], results
                assert next(r for r in results if r[0] == 409)[1]['code'] == 'INSUFFICIENT_STOCK'
                winner = next(i for i, r in enumerate(results) if r[0] == 201)
                original = results[winner]
                assert original[1]['sku'] == SKU and original[1]['quantity'] == QUANTITY
                assert original[2] == f"/api/reservations/{original[1]['id']}"
                assert ref.state(SKU) == EXPECTED_STATE
                assert lab.sql("SELECT sum(r.requested_quantity) FROM reservation r JOIN inventory_item i ON i.id=r.inventory_item_id WHERE i.sku='PESS'") == '3'
                replay = ref.reserve(origin, SKU, QUANTITY, keys[winner])
                assert replay == original and ref.state(SKU) == EXPECTED_STATE
                conflict = ref.reserve(origin, SKU, 2, keys[winner])
                assert conflict[0] == 409 and conflict[1]['code'] == 'IDEMPOTENCY_CONFLICT'
                assert ref.state(SKU) == EXPECTED_STATE
                summary = {'status': 'PASS', 'database': name, 'sku': SKU, 'initial': 5,
                           'quantity_each': QUANTITY, 'lock_waiters': 2,
                           'statuses': [r[0] for r in results], 'winner_key': keys[winner],
                           'state_after_race_replay_conflict': EXPECTED_STATE,
                           'committed_quantity': 3, 'replay_same_body_location': True,
                           'conflict': conflict[1]['code'], 'scope': 'Local synthetic PESS variation only; no restart or full suite'}
        finally:
            downstream.shutdown()
            worker.join(timeout=3)
            assert not worker.is_alive()
    (evidence/'variation.json').write_text(json.dumps(summary, indent=2)+'\n')
    print('PASS lesson25: two qty3 intents vs5, two waiters,201/409, state2:1:1:1:1, same-result replay, conflict409', flush=True)


if __name__ == '__main__':
    run()
