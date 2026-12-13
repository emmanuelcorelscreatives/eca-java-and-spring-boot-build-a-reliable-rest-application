#!/usr/bin/env python3
"""Exactly one legitimate slow-body reservation, real local DB, safe trace matching."""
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
from http.server import ThreadingHTTPServer


def run():
    assert not sys.flags.optimize and os.getuid() != 0
    assert os.environ.get('INVENTORY_CORRELATION_NEW_OWNED_CLUSTER') == 'confirmed'
    assert re.fullmatch(r'course18_trace_[a-f0-9]{16}', os.environ.get('INVENTORY_TEST_RELIABILITY_DB', ''))
    path = Path(os.environ['INVENTORY_PG_SOCKET'])
    assert path.is_absolute() and path.name == '.s.PGSQL.5432'
    assert stat.S_ISSOCK(path.stat().st_mode) and path.stat().st_uid == os.getuid()
    parent = path.parent.stat()
    assert parent.st_uid == os.getuid() and not parent.st_mode & 0o077
    assert int(re.search(r'^MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text(), re.M)[1]) >= 1024**2
    import reliability as ref
    import security_lab as security
    lab = ref.lab
    assert lab.JAR.is_file() and shutil.disk_usage(lab.EVIDENCE).free >= 1024**3
    assert lab.sql('SHOW listen_addresses') == ''
    assert lab.sql('SELECT inet_server_addr() IS NULL') == 't'
    assert lab.sql('SELECT current_user') == 'learner'
    assert lab.sql("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()") == 'learner'
    assert lab.sql("SELECT count(*) FROM pg_stat_activity WHERE backend_type='client backend' AND pid<>pg_backend_pid()") == '0'
    assert lab.sql("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'") == '0'
    fixtures = {f'LAB_{actor.upper()}_PASSWORD': secrets.token_urlsafe(24) for actor in ('alice','bob','operator')}
    marker = 'private-marker-' + secrets.token_hex(12)
    with ThreadingHTTPServer(('127.0.0.1', 0), ref.Dependency) as stub:
        stub.guard = threading.Lock();stub.mode = 'slow';stub.calls = 0
        worker = threading.Thread(target=stub.serve_forever, daemon=True);worker.start()
        try:
            with lab.app('correlation', '--spring.profiles.active=postgres,secured,correlation',
                         f'--inventory.dependency-url=http://127.0.0.1:{stub.server_port}/ready', extra_env=fixtures) as origin:
                lab.sql("INSERT INTO inventory_item(sku,available_quantity) VALUES ('TRACE',5)")
                alice = security.Session(origin, 'alice')
                token = alice.login('alice',fixtures['LAB_ALICE_PASSWORD'])
                request = urllib.request.Request(origin+'/api/reservations',
                    data=json.dumps({'sku':'TRACE','quantity':1}).encode(),
                    headers={'Content-Type':'application/json',token['header']:token['token'],
                             'X-Request-Id':marker,'X-Unused-Private':marker,'Idempotency-Key':marker})
                start = time.monotonic()
                try:response = alice.client.open(request, timeout=8)
                except urllib.error.HTTPError as rejected:response = rejected
                with response:
                    body = json.load(response);request_id = response.headers['X-Request-Id'];status = response.status
                elapsed = time.monotonic()-start
                assert status == 504 and body['code'] == 'DEPENDENCY_TIMEOUT'
                assert re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}',request_id) and request_id != marker
                assert elapsed < 2 and stub.calls == 1
                assert lab.sql("SELECT available_quantity FROM inventory_item WHERE sku='TRACE'") == '5'
                for table in ('reservation','audit_event','reservation_request'):
                    assert lab.sql(f'SELECT count(*) FROM {table}') == '0'
        finally:
            stub.shutdown();worker.join(timeout=3);assert not worker.is_alive()
    log = (lab.EVIDENCE/'correlation.log').read_text()
    events = re.findall(r'reservation_request request_id=([^\s]+) route=reservation_create status=(\d+) dependency=([A-Z]+) elapsed_ms=(\d+)',log)
    assert len(events) == 1 and events[0][:3] == (request_id,'504','TIMEOUT'), events
    assert 0 <= int(events[0][3]) < 2000
    assert all(value not in log for value in {marker,*fixtures.values(),*security.Session.sensitive})
    result={'status':'PASS','request_id':request_id,'response_status':status,'response_code':body['code'],
            'dependency_symptom':'TIMEOUT','server_elapsed_ms':int(events[0][3]),'client_elapsed_seconds':elapsed,
            'downstream_calls':stub.calls,'committed_stock':5,'reservation_audit_key_counts':[0,0,0],
            'matched_trace_events':1,'sensitive_markers_absent':True,'app_stub_stopped':True,
            'scope':'One actual synchronous slow-body request; no readiness/outage/recovery or full suite'}
    (lab.EVIDENCE/'correlation-results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS one slow-body request: response/log ID matches, TIMEOUT504, bounded measured duration, one stub call, no mutation or sensitive markers, app/stub stopped')

if __name__ == '__main__':run()
