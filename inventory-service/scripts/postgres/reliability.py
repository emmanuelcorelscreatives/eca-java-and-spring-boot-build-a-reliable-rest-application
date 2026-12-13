#!/usr/bin/env python3
"""Lessons 20–25: real concurrent HTTP and PostgreSQL checks on a separate empty lab DB."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import subprocess
import threading
import time
import urllib.error
import urllib.request
import verify as lab

import os
import re
lab.DATABASE = os.environ.get('INVENTORY_TEST_RELIABILITY_DB', 'inventory_reliability')
if not re.fullmatch(r'[a-z][a-z0-9_]{0,62}', lab.DATABASE):
    raise ValueError('Invalid private test database name')
POST = '/api/reservations'


def reserve(origin, sku, qty, key=None):
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    if key is not None:
        headers['Idempotency-Key'] = key
    req = urllib.request.Request(origin + POST, data=json.dumps({'sku': sku, 'quantity': qty}).encode(), headers=headers)
    started = time.monotonic()
    try:
        response = lab.CLIENT.open(req, timeout=8)
    except urllib.error.HTTPError as failure:
        response = failure
    with response:
        result = (response.status, json.load(response), response.headers.get('Location'))
    with (lab.EVIDENCE / 'reliability-http.jsonl').open('a') as log:
        print(json.dumps({'sku': sku, 'quantity': qty, 'key': key, 'status': result[0],
                          'body': result[1], 'location': result[2], 'seconds': time.monotonic() - started}), file=log)
    return result


def state(sku):
    # Only constant synthetic fixture identifiers are passed to this test helper.
    assert sku in {'OPT', 'PESS', 'DUP', 'ONCE', 'ALWAYS', 'DEP', 'HARD'}
    return lab.sql(f"""SELECT available_quantity || ':' || version || ':' || count(r.id) || ':' ||
        count(a.id) || ':' || count(k.reservation_id)
        FROM inventory_item i LEFT JOIN reservation r ON r.inventory_item_id=i.id
        LEFT JOIN audit_event a ON a.reservation_id=r.id
        LEFT JOIN reservation_request k ON k.reservation_id=r.id
        WHERE i.sku='{sku}' GROUP BY i.id""")


@contextmanager
def hold_stock(sku):
    assert sku in {'OPT', 'PESS'}
    cmd = ['psql', '-X', '-w', '-At', '-v', 'ON_ERROR_STOP=1', '-h', str(lab.SOCKET.parent),
           '-p', '5432', '-U', 'learner', '-d', lab.DATABASE]
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               env=lab.PG_ENV, text=True)
    try:
        process.stdin.write(f"BEGIN; SET LOCAL idle_in_transaction_session_timeout='8000ms'; SELECT 'held' FROM inventory_item WHERE sku='{sku}' FOR UPDATE;\n")
        process.stdin.flush()
        import select
        assert select.select([process.stdout], [], [], 3)[0], 'row-lock setup timed out'
        assert process.stdout.readline().strip() == 'BEGIN'
        assert process.stdout.readline().strip() == 'SET'
        assert process.stdout.readline().strip() == 'held'
        yield
    finally:
        if process.poll() is None:
            try:
                process.stdin.write('ROLLBACK;\n\\q\n')
                process.stdin.flush()
                process.wait(timeout=5)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                process.kill()
                process.wait(timeout=5)
        process.stdin.close()
        process.stdout.close()


def race(origin, sku, mode):
    endpoint = 'update inventory_item%' if mode == 'optimistic' else 'select%inventory_item%for %'
    # The holder makes both contenders reach their real PostgreSQL lock boundary.
    # pg_stat_activity proves which SQL is waiting before the holder is released.
    with ThreadPoolExecutor(max_workers=2) as pool:
        with hold_stock(sku):
            pending = [pool.submit(reserve, origin, sku, 4, f'{sku}-{n}') for n in range(2)]
            deadline = time.monotonic() + 1.5
            while True:
                count = int(lab.sql(f"SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND wait_event_type='Lock' AND lower(query) LIKE '{endpoint}'"))
                if count == 2:
                    break
                assert time.monotonic() < deadline, f'{mode}: did not observe both lock waiters'
                time.sleep(.02)
        results = [f.result(timeout=9) for f in pending]
    assert sorted(r[0] for r in results) == [201, 409], results
    assert next(r for r in results if r[0] == 409)[1]['code'] == 'INSUFFICIENT_STOCK'
    assert state(sku) == '1:1:1:1:1'
    print(f'PASS {mode}: two actual {endpoint} lock waiters; 201/409; committed 1:1:1:1:1', flush=True)


class Dependency(BaseHTTPRequestHandler):
    def do_GET(self):
        with self.server.guard:
            self.server.calls += 1
            mode = self.server.mode
        if mode == 'slow':
            self.send_response(200)
            self.send_header('Content-Length', '1')
            self.end_headers()
            time.sleep(.8)  # Slow BODY, not only slow connection or headers.
            try:
                self.wfile.write(b'x')
            except OSError:
                pass
        else:
            self.send_response(200 if mode == 'ready' else 503)
            self.send_header('Content-Length', '0')
            self.end_headers()

    def log_message(self, *_):
        pass


def run():
    assert lab.sql('SHOW listen_addresses') == ''
    assert lab.sql('SELECT inet_server_addr() IS NULL') == 't'
    assert lab.sql("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'") == '0'
    with lab.app('optimistic', '--inventory.lock-mode=optimistic', '--inventory.lock-timeout-ms=3000') as origin:
        assert lab.history() == '1,2,3,4'
        lab.sql("INSERT INTO inventory_item (sku, available_quantity) VALUES ('OPT',5),('PESS',5),('DUP',5),('ONCE',5),('ALWAYS',5),('DEP',5),('HARD',5)")
        lab.http(origin, '/api/inventory/OPT', 200)  # warm routing/JPA before timed contention
        race(origin, 'OPT', 'optimistic')
        assert 'lock_mode=optimistic attempt=1 retry=true' in (lab.EVIDENCE / 'optimistic.log').read_text()
        # One key, two simultaneous API calls. One write; both reproduce 201 + same Location.
        barrier = threading.Barrier(2, timeout=3)
        def submit_duplicate():
            barrier.wait()
            return reserve(origin, 'DUP', 2, 'same-key')
        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = [pool.submit(submit_duplicate) for _ in range(2)]
            first, second = [f.result(timeout=9) for f in pending]
        assert first == second and first[0] == 201 and first[2] == f"/api/reservations/{first[1]['id']}"
        assert state('DUP') == '3:1:1:1:1'
        assert reserve(origin, 'DUP', 1, 'same-key')[1]['code'] == 'IDEMPOTENCY_CONFLICT'
        assert reserve(origin, 'DEP', 2, 'same-key')[1]['code'] == 'IDEMPOTENCY_CONFLICT'
        assert reserve(origin, 'DEP', 2, 'bad key')[0] == 400
        assert state('DUP') == '3:1:1:1:1' and state('DEP') == '5:0:0:0:0'
        print('PASS concurrent duplicate and payload/SKU conflict; one committed identity', flush=True)
        lab.sql(fixture='retry-faults.sql')
        try:
            assert reserve(origin, 'ONCE', 1, 'once')[0] == 201
            assert lab.sql('SELECT last_value FROM lab_once_attempts') == '2'
            assert state('ONCE') == '4:1:1:1:1'
            # An already committed key bypasses every write and never repeats the fault/dependency.
            assert reserve(origin, 'ONCE', 1, 'once')[0] == 201
            assert lab.sql('SELECT last_value FROM lab_once_attempts') == '2'
            exhausted = reserve(origin, 'ALWAYS', 1, 'always')
            assert exhausted[0] == 503 and exhausted[1]['code'] == 'RETRY_EXHAUSTED'
            assert lab.sql('SELECT last_value FROM lab_always_attempts') == '3'
            assert state('ALWAYS') == '5:0:0:0:0'
            assert lab.sql("SELECT count(*) FROM reservation_request WHERE request_key='always'") == '0'
            hard = reserve(origin, 'HARD', 1, 'hard')
            assert hard[0] == 500 and lab.sql('SELECT last_value FROM lab_hard_attempts') == '1'
            assert state('HARD') == '5:0:0:0:0'
            assert lab.sql("SELECT count(*) FROM reservation_request WHERE request_key='hard'") == '0'
        finally:
            lab.sql(fixture='remove-retry-faults.sql')
        print('PASS real insert SQLSTATE 40001 once -> 2 attempts, persistent -> 3 capped, nontransient -> 1, no duplicate commit', flush=True)
    with ThreadingHTTPServer(('127.0.0.1', 0), Dependency) as downstream:
        downstream.guard = threading.Lock()
        downstream.mode, downstream.calls = 'slow', 0
        server = threading.Thread(target=downstream.serve_forever, daemon=True)
        server.start()
        try:
            url = f'http://127.0.0.1:{downstream.server_port}/ready'
            with lab.app('pessimistic', '--inventory.lock-mode=pessimistic', '--inventory.lock-timeout-ms=3000', f'--inventory.dependency-url={url}') as origin:
                assert reserve(origin, 'DUP', 2, 'same-key') == first
                assert downstream.calls == 0  # durable replay after real app restart
                started = time.monotonic()
                slow = reserve(origin, 'DEP', 1, 'dependency-key')
                assert slow[0] == 504 and slow[1]['code'] == 'DEPENDENCY_TIMEOUT'
                elapsed = time.monotonic() - started
                assert elapsed < 2 and downstream.calls == 1
                print(f'Observed slow-body deadline: {elapsed:.3f}s, downstream calls=1', flush=True)
                assert state('DEP') == '5:0:0:0:0'
                assert lab.sql("SELECT count(*) FROM reservation_request WHERE request_key='dependency-key'") == '0'
                with downstream.guard:
                    downstream.mode = 'unavailable'
                failure = reserve(origin, 'DEP', 1, 'dependency-key')
                assert failure[0] == 503 and failure[1]['code'] == 'DEPENDENCY_UNAVAILABLE'
                assert downstream.calls == 2 and state('DEP') == '5:0:0:0:0'
                with downstream.guard:
                    downstream.mode = 'ready'
                assert reserve(origin, 'DEP', 1, 'dependency-key')[0] == 201
                assert downstream.calls == 3 and state('DEP') == '4:1:1:1:1'
                race(origin, 'PESS', 'pessimistic')
                assert 'lock_mode=pessimistic attempt=' not in (lab.EVIDENCE / 'pessimistic.log').read_text()
                print('PASS durable replay after restart, actual slow body 504 and downstream 503, zero failed mutations; recovery 201', flush=True)
        finally:
            downstream.shutdown()
            server.join(timeout=3)
            assert not server.is_alive()


if __name__ == '__main__':
    import sys
    if sys.flags.optimize or not lab.JAR.is_file():
        sys.exit('Build the opt-in jar and run without Python -O')
    run()
