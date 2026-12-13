#!/usr/bin/env python3
"""Focused synthetic readiness comparison; new owned DB/evidence, no suite replay."""
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import sys
import threading
import urllib.error
import urllib.request
import re
import shutil
import stat


def run():
    assert not sys.flags.optimize and os.getuid() != 0
    assert os.environ.get('INVENTORY_READINESS_NEW_OWNED_CLUSTER') == 'confirmed'
    assert re.fullmatch(r'course18_ready_[a-f0-9]{16}', os.environ.get('INVENTORY_TEST_RELIABILITY_DB', ''))
    path = Path(os.environ['INVENTORY_PG_SOCKET'])
    assert path.is_absolute() and path.name == '.s.PGSQL.5432'
    assert stat.S_ISSOCK(path.stat().st_mode) and path.stat().st_uid == os.getuid()
    parent = path.parent.stat()
    assert parent.st_uid == os.getuid() and not parent.st_mode & 0o077
    assert int(re.search(r'^MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text(), re.M)[1]) >= 1024**2
    import reliability as ref
    import security_lab as security
    lab = ref.lab
    assert lab.JAR.is_file() and not sys.flags.optimize
    assert lab.sql('SHOW listen_addresses') == ''
    assert lab.sql('SELECT inet_server_addr() IS NULL') == 't'
    assert lab.sql('SELECT current_user') == 'learner'
    assert lab.sql("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()") == 'learner'
    assert shutil.disk_usage(lab.EVIDENCE).free >= 1024**3
    assert lab.sql("SELECT count(*) FROM pg_stat_activity WHERE backend_type='client backend' AND pid<>pg_backend_pid()") == '0'
    assert lab.sql("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'") == '0'
    observations = []
    def health(origin, path, expected, state):
        request = urllib.request.Request(origin+path)
        try:
            response = lab.CLIENT.open(request, timeout=8)
        except urllib.error.HTTPError as rejected:
            response = rejected
        with response:
            body = json.load(response)
            assert response.status == expected and body['status'] == state, (response.status, body)
            assert 'components' not in body and 'details' not in body
            assert set(body) <= {'status', 'groups'}
            observations.append({'path': path, 'status': response.status, 'body': body})
    fixture = {f'LAB_{actor.upper()}_PASSWORD':secrets.token_urlsafe(24) for actor in ('alice','bob','operator')}
    with ThreadingHTTPServer(('127.0.0.1', 0), ref.Dependency) as stub:
        stub.guard = threading.Lock()
        stub.mode, stub.calls = 'ready', 0
        worker = threading.Thread(target=stub.serve_forever, daemon=True)
        worker.start()
        try:
            with lab.app('readiness', '--spring.profiles.active=postgres,secured,readiness',
                         f'--inventory.dependency-url=http://127.0.0.1:{stub.server_port}/ready', extra_env=fixture) as origin:
                lab.sql("INSERT INTO inventory_item(sku,available_quantity) VALUES ('HEALTH',5)")
                health(origin, '/actuator/health/liveness', 200, 'UP')
                health(origin, '/actuator/health/readiness', 200, 'UP')
                alice = security.Session(origin, 'alice')
                token = alice.login('alice',fixture['LAB_ALICE_PASSWORD'])
                with stub.guard:
                    stub.mode = 'unavailable'
                health(origin, '/actuator/health/readiness', 503, 'DOWN')
                health(origin, '/actuator/health/liveness', 200, 'UP')
                health(origin, '/actuator/health', 503, 'DOWN')
                # Current customer reservation dependency contract stays 503.
                headers = {'Content-Type':'application/json', token['header']:token['token']}
                payload = json.dumps({'sku':'HEALTH','quantity':2}).encode()
                failed, _ = alice.request('/api/reservations',503,data=payload,headers=headers)
                assert failed['code'] == 'DEPENDENCY_UNAVAILABLE'
                assert lab.sql("SELECT available_quantity FROM inventory_item WHERE sku='HEALTH'") == '5'
                assert lab.sql('SELECT count(*) FROM reservation') == '0'
                with stub.guard:
                    stub.mode = 'ready'
                health(origin, '/actuator/health/readiness', 200, 'UP')
                row, response = alice.request('/api/reservations',201,data=payload,headers=headers)
                assert row['sku']=='HEALTH' and row['quantity']==2
                assert response['Location']==f"/api/reservations/{row['id']}"
                assert alice.request(response['Location'],200)[0] == row
                alice.request('/actuator/health/reservationReadiness',403)
                alice.request('/actuator/env',403)
                assert lab.sql("SELECT available_quantity FROM inventory_item WHERE sku='HEALTH'") == '3'
                assert lab.sql('SELECT count(*) FROM reservation') == '1'
        finally:
            stub.shutdown();worker.join(timeout=3)
            assert not worker.is_alive()
    app_log = (lab.EVIDENCE/'readiness.log').read_text()
    assert all(value not in app_log for value in set(fixture.values()) | security.Session.sensitive)
    (lab.EVIDENCE/'readiness-results.json').write_text(json.dumps({'status':'PASS','observations':observations,'owned_stub_stopped':True,'scope':'Real DB + loopback dependency, healthy/unavailable/healthy; no DB outage or slow branch rerun'},indent=2)+'\n')
    print('PASS readiness UP/DOWN/UP with live DB, liveness UP during unavailable stub, minimal anonymous health, unchanged reservation failure/success, protected internal paths, stopped app/stub')

if __name__ == '__main__':
    run()
