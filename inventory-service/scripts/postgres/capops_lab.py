#!/usr/bin/env python3
"""One combined readiness/trace recovery check on a fresh owned Unix-only DB."""
import hashlib
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def run():
    assert not sys.flags.optimize and os.getuid() != 0
    assert os.environ.get('INVENTORY_CAPOPS_NEW_OWNED_CLUSTER') == 'confirmed'
    database = os.environ.get('INVENTORY_TEST_RELIABILITY_DB', '')
    assert re.fullmatch(r'course18_capops_[a-f0-9]{16}', database)
    socket = Path(os.environ['INVENTORY_PG_SOCKET'])
    assert socket.is_absolute() and socket.name == '.s.PGSQL.5432'
    assert stat.S_ISSOCK(socket.stat().st_mode) and socket.stat().st_uid == os.getuid()
    parent = socket.parent.stat()
    assert parent.st_uid == os.getuid() and not parent.st_mode & 0o077
    assert os.sched_getaffinity(0) == {20, 21, 22, 23}
    java_options = '-Xms32m -Xmx256m -XX:ActiveProcessorCount=4'
    assert os.environ.get('JAVA_TOOL_OPTIONS') == java_options
    assert not any(os.environ.get(k) for k in ('JDK_JAVA_OPTIONS', '_JAVA_OPTIONS'))
    assert int(re.search(r'^MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text(), re.M)[1]) >= 1024**2
    import reliability as ref
    import security_lab as security

    lab = ref.lab
    assert shutil.disk_usage(lab.EVIDENCE).free >= 1024**3
    jar_sha = hashlib.sha256(lab.JAR.read_bytes()).hexdigest()
    assert jar_sha == '9417a4b90f9efbeace01e96ba13e3e15c5b817f5cb10354901dac595656ceb58'
    assert lab.sql('SHOW listen_addresses') == ''
    assert lab.sql('SELECT inet_server_addr() IS NULL') == 't'
    assert lab.sql('SELECT current_user') == 'learner'
    assert lab.sql('SELECT current_database()') == database
    assert lab.sql('SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()') == 'learner'
    assert lab.sql("SELECT count(*) FROM pg_stat_activity WHERE backend_type='client backend' AND pid<>pg_backend_pid()") == '0'
    assert lab.sql("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'") == '0'

    profiles = 'postgres,secured,readiness,correlation'
    fixtures = {f'LAB_{role}_PASSWORD': secrets.token_urlsafe(24) for role in ('ALICE', 'BOB', 'OPERATOR')}
    rejected_key, recovery_key, marker = (secrets.token_hex(24) for _ in range(3))
    assert len({rejected_key, recovery_key, marker}) == 3
    private = {rejected_key, recovery_key, marker, *fixtures.values()}
    state_query = """SELECT i.available_quantity || ':' || i.version || ':' ||
        (SELECT count(*) FROM reservation) || ':' ||
        (SELECT coalesce(sum(requested_quantity),0) FROM reservation) || ':' ||
        (SELECT count(*) FROM audit_event) || ':' ||
        (SELECT count(*) FROM reservation_request)
        FROM inventory_item i WHERE i.sku='CAP-OPS'"""
    result = {'status': 'INCOMPLETE', 'profiles': profiles, 'lock_mode': 'pessimistic',
              'jar_sha256': jar_sha, 'cpu_affinity': sorted(os.sched_getaffinity(0)),
              'java_options': java_options, 'states': {}, 'events': [], 'write_slots_started': [],
              'state_columns': ['stock', 'version', 'reservations', 'quantity_sum', 'audits', 'keys'],
              'scope': 'Owner O only; no independent capstone, restore, real DB outage, or capacity claim'}

    def record():
        (lab.EVIDENCE / 'capops-results.json').write_text(json.dumps(result, indent=2) + '\n')

    def snapshot(label, expected):
        observed = lab.sql(state_query)
        result['states'][label] = observed
        record()
        assert observed == expected, label

    trace_log = lab.EVIDENCE / 'capops.log'

    def events():
        return re.findall(r'reservation_request request_id=(\S+) route=reservation_create '
                          r'status=(\d+) dependency=([A-Z]+) elapsed_ms=(\d+)$',
                          trace_log.read_text(), re.M)

    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with ThreadingHTTPServer(('127.0.0.1', 0), ref.Dependency) as stub:
        stub.guard = threading.Lock()
        stub.mode, stub.calls = 'ready', 0
        stub_url = f'http://127.0.0.1:{stub.server_port}/ready'
        worker = threading.Thread(target=stub.serve_forever, daemon=True)
        worker.start()

        def exchange(label, url, category, *, headers=None, payload=None):
            row = {'step': label, 'category': category, 'method': 'POST' if payload else 'GET'}
            start = time.monotonic()
            with stub.guard:
                before = stub.calls
            if payload:
                result['write_slots_started'].append(label)
                record()  # Durable before the write; an interrupted slot is unresolved.
            try:
                req = urllib.request.Request(url, headers=headers or {}, data=payload)
                try:
                    response = client.open(req, timeout=2 if category == 'direct_stub' else 8)
                except urllib.error.HTTPError as response_error:
                    response = response_error
                with response:
                    row['status'] = response.status
                    if payload:
                        row['request_id'] = response.headers.get('X-Request-Id')
                        assert len(response.headers.get_all('X-Request-Id') or []) <= 1
                    if category in ('business', 'own_read'):
                        row['location'] = response.headers.get('Location')
                    raw = response.read(4097)
                    assert len(raw) <= 4096
                    row['body'] = json.loads(raw) if raw else None
                return row
            except Exception as error:
                row['error_type'] = type(error).__name__
                raise
            finally:
                row['elapsed_seconds'] = time.monotonic() - start
                with stub.guard:
                    row['stub_calls_delta'] = stub.calls - before
                # Do not persist a response that unexpectedly echoes a fixture secret.
                encoded = json.dumps(row)
                if any(secret in encoded for secret in private | security.Session.sensitive):
                    row = {'step': label, 'status': row.get('status'), 'error_type': 'sensitive_echo'}
                    with (lab.EVIDENCE / 'http-observations.jsonl').open('a') as out:
                        print(json.dumps(row), file=out)
                    raise ValueError('Unexpected sensitive echo; response not retained')
                with (lab.EVIDENCE / 'http-observations.jsonl').open('a') as out:
                    print(encoded, file=out)

        def health(origin, label, group, status, state, calls):
            row = exchange(label, origin + '/actuator/health/' + group, 'health')
            assert row['status'] == status and row['body'] == {'status': state}, label
            assert row['stub_calls_delta'] == calls, label

        def business(origin, label, quantity, key, status, symptom, headers):
            row = exchange(label, origin + '/api/reservations', 'business',
                           headers=headers | {'Idempotency-Key': key},
                           payload=json.dumps({'sku': 'CAP-OPS', 'quantity': quantity}).encode())
            assert row['status'] == status and row['stub_calls_delta'] == 1, label
            request_id = row['request_id']
            assert str(uuid.UUID(request_id, version=4)) == request_id, label
            assert row['elapsed_seconds'] <= 8, label
            deadline = time.monotonic() + 2
            while len(events()) < len(result['write_slots_started']) and time.monotonic() < deadline:
                time.sleep(.02)
            found = [event for event in events() if event[0] == request_id]
            assert len(found) == 1 and found[0][1:3] == (str(status), symptom), label
            elapsed = int(found[0][3])
            assert 0 <= elapsed <= 8000, label
            result['events'].append({'step': label, 'request_id': request_id, 'status': status,
                                     'route': 'reservation_create', 'dependency': symptom, 'elapsed_ms': elapsed})
            record()
            return row

        try:
            baseline = exchange('ready-stub-baseline', stub_url, 'direct_stub')
            assert baseline['status'] == 200 and baseline['stub_calls_delta'] == 1
            with lab.app('capops', f'--spring.profiles.active={profiles}', '--inventory.lock-mode=pessimistic',
                         f'--inventory.dependency-url={stub_url}', extra_env=fixtures) as origin:
                try:
                    health(origin, 'baseline-liveness', 'liveness', 200, 'UP', 0)
                    health(origin, 'baseline-readiness', 'readiness', 200, 'UP', 1)
                    assert lab.history() == '1,2,3,4'
                    lab.sql("INSERT INTO inventory_item(sku,available_quantity) VALUES ('CAP-OPS',5)")
                    snapshot('initial', '5:0:0:0:0:0')
                    alice = security.Session(origin, 'alice')
                    alice.client.add_handler(NoRedirect())
                    token = alice.login('alice', fixtures['LAB_ALICE_PASSWORD'])
                    cookie = '; '.join(f'{item.name}={item.value}' for item in alice.jar)
                    headers = {'Content-Type': 'application/json', token['header']: token['token'],
                               'Cookie': cookie, 'X-Request-Id': marker}
                    with stub.guard:
                        stub.mode = 'unavailable'
                    health(origin, 'unavailable-readiness', 'readiness', 503, 'DOWN', 1)
                    health(origin, 'unavailable-liveness', 'liveness', 200, 'UP', 0)
                    rejected = business(origin, 'unavailable-intent', 1, rejected_key, 503, 'UNAVAILABLE', headers)
                    assert rejected['body']['code'] == 'DEPENDENCY_UNAVAILABLE' and rejected['location'] is None
                    snapshot('after_unavailable', '5:0:0:0:0:0')
                    with stub.guard:
                        stub.mode = 'ready'
                    health(origin, 'recovered-readiness', 'readiness', 200, 'UP', 1)
                    health(origin, 'recovered-liveness', 'liveness', 200, 'UP', 0)
                    created = business(origin, 'fresh-recovery-intent', 2, recovery_key, 201, 'NONE', headers)
                    row = created['body']
                    assert type(row['id']) is int and row['id'] > 0
                    assert row == {'id': row['id'], 'sku': 'CAP-OPS', 'quantity': 2}
                    location = f"/api/reservations/{row['id']}"
                    assert created['location'] == location and created['request_id'] != rejected['request_id']
                    own = exchange('own-reservation-read', origin + location, 'own_read', headers={'Cookie': cookie})
                    assert own['status'] == 200 and own['body'] == row and own['stub_calls_delta'] == 0
                    snapshot('after_recovery', '3:1:1:2:1:1')
                    # Compare the random key by digest, without putting the key in sql.log.
                    digest = hashlib.sha256(recovery_key.encode()).hexdigest()
                    assert lab.sql(f"""SELECT count(*) FROM reservation r
                        JOIN inventory_item i ON i.id=r.inventory_item_id
                        JOIN audit_event a ON a.reservation_id=r.id AND a.event_type='CREATED'
                        JOIN reservation_request k ON k.reservation_id=r.id AND k.customer_id=r.customer_id
                        WHERE i.sku='CAP-OPS' AND r.customer_id='alice' AND r.id={row['id']}
                        AND r.requested_quantity=2 AND k.sku=i.sku AND k.quantity=r.requested_quantity
                        AND encode(sha256(convert_to(k.request_key,'UTF8')),'hex')='{digest}'""") == '1'
                    result['owner_audit_key_link_verified'] = True
                except Exception:
                    # Read independently; never send a second write on an uncertain outcome.
                    try:
                        result['states']['failure_readback'] = lab.sql(state_query)
                    except Exception:
                        result['states']['failure_readback'] = 'unavailable; inspect sql.log'
                    raise
            output = trace_log.read_text()
            assert len(events()) == output.count('reservation_request request_id=') == 2
            assert 'Reservation transaction rolled back:' not in output
            assert all(value not in output for value in private | security.Session.sensitive)
            assert stub.calls == 6  # Direct baseline 1 + readiness 3 + business 2.
            result.update(status='PASS', sensitive_literals_absent=True, app_stopped=True)
        except Exception as error:
            result['failure_type'] = type(error).__name__
            raise
        finally:
            stub.shutdown()
            worker.join(timeout=3)
            result.update(stub_stopped=not worker.is_alive(), stub_port=stub.server_port, stub_calls=stub.calls)
            if worker.is_alive():
                result['status'] = 'INCOMPLETE'
            record()
            assert not worker.is_alive()
    print('PASS: combined readiness UP/DOWN/UP, liveness UP, correlated 503/201, own 200 and SQL conservation')


if __name__ == '__main__':
    run()
