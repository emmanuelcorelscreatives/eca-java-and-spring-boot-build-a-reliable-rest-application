#!/usr/bin/env python3
"""One bounded synthetic Lesson45 workload, not a throughput benchmark."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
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

WAVES = 4
SKU = 'LOAD-45'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Count the actual response, never follow/replay it.


def run():
    assert not sys.flags.optimize and os.getuid() != 0
    assert os.environ.get('INVENTORY_LOAD45_NEW_OWNED_CLUSTER') == 'confirmed'
    assert re.fullmatch(r'course18_load_[a-f0-9]{16}', os.environ.get('INVENTORY_TEST_RELIABILITY_DB', ''))
    path = Path(os.environ['INVENTORY_PG_SOCKET'])
    assert path.is_absolute() and path.name == '.s.PGSQL.5432'
    assert stat.S_ISSOCK(path.stat().st_mode) and path.stat().st_uid == os.getuid()
    parent = path.parent.stat()
    assert parent.st_uid == os.getuid() and not parent.st_mode & 0o077
    assert os.sched_getaffinity(0) == {20,21,22,23}, 'second envelope requires CPUs20–23'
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
    evidence = lab.EVIDENCE / 'http-observations.jsonl'
    guard = threading.Lock()
    results = []
    launched = []
    summary = {'status':'INCOMPLETE','waves':WAVES,'concurrency':3,'scheduled':12,'initial_stock':8,
               'database':lab.DATABASE,'jar_sha256':hashlib.sha256(lab.JAR.read_bytes()).hexdigest(),
               'measurement_limit_seconds':30,'request_socket_timeout_max_seconds':8,
               'scope':'One local fixed-count observation, not throughput/capacity or scale extrapolation'}

    def checkpoint():
        summary['submitted_slots'] = launched
        summary['completed_http'] = sum('status' in r for r in results)
        summary['status_counts'] = dict(Counter(str(r['status']) for r in results if 'status' in r))
        summary['unexpected_http'] = [r['slot'] for r in results if 'status' in r and r['status'] != r['expected_status']]
        summary['unresolved_slots'] = sorted(set(launched) - {r['slot'] for r in results if r.get('classification') == 'known'})
        summary['observation_errors'] = [r['slot'] for r in results if 'error_type' in r]
        (lab.EVIDENCE/'load45-results.json').write_text(json.dumps(summary,indent=2)+'\n')

    def snapshot():
        return lab.sql("""SELECT i.available_quantity || ':' || i.version || ':' ||
            (SELECT count(*) FROM reservation) || ':' ||
            (SELECT coalesce(sum(requested_quantity),0) FROM reservation) || ':' ||
            (SELECT count(*) FROM audit_event) || ':' ||
            (SELECT count(*) FROM reservation_request) || ':' ||
            (SELECT count(*) FROM reservation r WHERE r.inventory_item_id=i.id AND r.customer_id='alice'
             AND r.requested_quantity=1
             AND (SELECT count(*) FROM audit_event a WHERE a.reservation_id=r.id AND a.event_type='CREATED')=1
             AND (SELECT count(*) FROM reservation_request k WHERE k.reservation_id=r.id AND k.customer_id=r.customer_id
                  AND k.sku=i.sku AND k.quantity=r.requested_quantity)=1)
            FROM inventory_item i WHERE i.sku='LOAD-45'""")

    def exchange(origin, cookie, token, slot, write, expected, deadline, batch=None):
        if batch is not None:
            batch.wait(timeout=2)
        started = time.monotonic()
        row = {'slot':slot,'method':'POST' if write else 'GET','expected_status':expected}
        item_path = '/api/inventory/' + SKU
        try:
            remaining = deadline - started
            if remaining <= 0:
                raise TimeoutError('window ended before send')
            headers = {'Accept':'application/json','Cookie':cookie}
            if write:
                headers.update({'Content-Type':'application/json',token['header']:token['token'],
                                'Idempotency-Key':'lesson45-'+slot})
            request = urllib.request.Request(origin+('/api/reservations' if write else item_path),
                    headers=headers,data=json.dumps({'sku':SKU,'quantity':1}).encode() if write else None)
            client = urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
            with guard:
                if batch is not None:
                    launched.append(slot)
            try:
                response = client.open(request,timeout=min(8,remaining))
            except urllib.error.HTTPError as failed:
                response = failed
            with response:
                row['status'] = response.status
                row['location'] = response.headers.get('Location')
                body = response.read(4097)
                assert len(body) <= 4096
                row['body'] = json.loads(body)
            if row['status'] == 201 and write:
                b = row['body']
                assert type(b.get('id')) is int and b['id'] > 0
                assert b == {'id':b['id'],'sku':SKU,'quantity':1}
                assert row['location'] == f"/api/reservations/{b['id']}"
            elif not write and row['status'] == 200:
                assert row['body']['sku'] == SKU and 0 <= row['body']['available'] <= 8
            elif write and (row['status'],row['body'].get('code')) in {
                    (504,'DEPENDENCY_TIMEOUT'),(503,'DEPENDENCY_UNAVAILABLE'),(503,'LOCK_TIMEOUT'),
                    (409,'INSUFFICIENT_STOCK')}:
                pass  # Explicit known rejection; no retry, still an unexpected workload result.
            else:
                raise ValueError('unclassified HTTP outcome')
            row['classification'] = 'known'
            assert time.monotonic() <= deadline, 'outside observation window'
            return row
        except Exception as error:
            row['classification'] = 'ambiguous_or_unclassified'
            row['error_type'] = type(error).__name__
            raise
        finally:
            row['elapsed_seconds'] = time.monotonic()-started
            with guard:
                if batch is not None:
                    results.append(row)
                with evidence.open('a') as log:
                    print(json.dumps(row),file=log)

    with ThreadingHTTPServer(('127.0.0.1',0),ref.Dependency) as stub:
        stub.guard = threading.Lock(); stub.mode = 'ready'; stub.calls = 0
        worker = threading.Thread(target=stub.serve_forever,daemon=True);worker.start()
        try:
            with lab.app('load45','--spring.profiles.active=postgres,secured,correlation',
                         '--inventory.lock-mode=pessimistic',
                         f'--inventory.dependency-url=http://127.0.0.1:{stub.server_port}/ready',extra_env=fixtures) as origin:
                # Read-only admission measurements; never warm a reservation write.
                baseline=[]
                client=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
                t=time.monotonic()
                with client.open(f'http://127.0.0.1:{stub.server_port}/ready',timeout=2) as response:
                    assert response.status==200
                    response.read()
                baseline.append({'target':'ready_stub','status':200,'elapsed_seconds':time.monotonic()-t})
                for path_label in ('/actuator/health/liveness','/actuator/health/readiness','/actuator/health'):
                    t=time.monotonic()
                    try: response=client.open(origin+path_label,timeout=8)
                    except urllib.error.HTTPError as rejected:response=rejected
                    with response:
                        status=response.status
                        raw=response.read(4097)
                        if path_label=='/actuator/health':
                            assert status==200 and json.loads(raw)['status']=='UP'
                    baseline.append({'target':path_label,'status':status,'elapsed_seconds':time.monotonic()-t,
                                     'note':'group not enabled in unchanged profiles if401/403/404'})
                summary['read_only_baseline']=baseline
                summary['baseline_stub_calls']=stub.calls
                summary['cpu_affinity']=sorted(os.sched_getaffinity(0))
                summary['java_processor_count']=4
                assert lab.history() == '1,2,3,4'
                lab.sql("INSERT INTO inventory_item(sku,available_quantity) VALUES ('LOAD-45',8)")
                alice = security.Session(origin,'alice')
                token = alice.login('alice',fixtures['LAB_ALICE_PASSWORD'])
                # Reuse one established session; never share a mutable cookie jar across threads.
                cookie = '; '.join(f'{item.name}={item.value}' for item in alice.jar)
                initial = exchange(origin,cookie,token,'initial-read',False,200,time.monotonic()+8)
                assert initial['status']==200 and initial['body']=={'sku':SKU,'available':8}
                summary['state_columns'] = ['stock','version','reservations','committed_quantity','audits','keys','fully_linked']
                summary['initial_state'] = snapshot()
                assert summary['initial_state']=='8:0:0:0:0:0:0' and stub.calls==summary['baseline_stub_calls']
                ids = set()
                with ThreadPoolExecutor(max_workers=3) as pool:
                    start = time.monotonic()
                    deadline = start+30
                    try:
                        for wave in range(1,WAVES+1):
                            assert time.monotonic() < deadline and deadline-time.monotonic() >= 2
                            barrier = threading.Barrier(4)
                            futures = [pool.submit(exchange,origin,cookie,token,f'w{wave}-{label}',write,
                                        201 if write else 200,deadline,barrier)
                                       for label,write in [('read',False),('write-a',True),('write-b',True)]]
                            if wave == 1:
                                # Start measured time immediately before first wave release.
                                start = time.monotonic()
                            barrier.wait(timeout=2)
                            # Collect all three outcomes before considering another wave.
                            errors=[]
                            for future in futures:
                                try:
                                    future.result(timeout=max(0.001,deadline-time.monotonic()))
                                except Exception as error:
                                    errors.append(type(error).__name__)
                            checkpoint()
                            if errors:
                                raise RuntimeError('ambiguous/unclassified outcome; no further wave')
                    finally:
                        summary['measured_seconds'] = time.monotonic()-start
                assert summary['measured_seconds'] <= 30 and len(launched)==len(set(launched))==len(results)==12
                writes=[r for r in results if r['method']=='POST' and r['status']==201]
                ids={r['body']['id'] for r in writes}
                count=len(writes)
                assert len(ids)==count
                summary['successful_writes']=count
                summary['failed_writes']=8-count
                summary['strict_expected_counts_met']=Counter(r['status'] for r in results)=={200:4,201:8}
                summary['measured_downstream_calls']=stub.calls-summary['baseline_stub_calls']
                assert summary['measured_downstream_calls']==8
                final=exchange(origin,cookie,token,'final-read',False,200,time.monotonic()+8)
                assert final['status']==200 and final['body']=={'sku':SKU,'available':8-count}
                summary['state_before_shortage']=snapshot()
                assert summary['state_before_shortage']==f'{8-count}:{count}:{count}:{count}:{count}:{count}:{count}'
                assert lab.sql("SELECT coalesce(string_agg(id::text, ',' ORDER BY id),'') FROM reservation")==','.join(map(str,sorted(ids)))
                assert lab.sql("SELECT coalesce(string_agg(request_key, ',' ORDER BY request_key),'') FROM reservation_request")==','.join(sorted('lesson45-'+r['slot'] for r in writes))
                summary['conservation_met']=True
                summary['ninth_outside_measurement']={'status':'NOT_RUN','reason':'stock not zero'}
                if count==8:
                    shortage=exchange(origin,cookie,token,'ninth-shortage',True,409,time.monotonic()+8)
                    assert shortage['status']==409 and shortage['body']['code']=='INSUFFICIENT_STOCK' and shortage['location'] is None
                    summary['ninth_outside_measurement']={'status':409,'code':'INSUFFICIENT_STOCK'}
                    summary['state_after_shortage']=snapshot()
                    assert summary['state_after_shortage']==summary['state_before_shortage']
                assert stub.calls==summary['baseline_stub_calls']+8+(count==8)
        except Exception as failure:
            summary['failure_type'] = type(failure).__name__
            # Best-effort independent post-failure state; never submit another write.
            try:
                summary['failure_snapshot'] = snapshot()
            except Exception:
                summary['failure_snapshot'] = 'unavailable; inspect sql.log'
            checkpoint()
            raise
        finally:
            stub.shutdown();worker.join(timeout=3)
            assert not worker.is_alive()
    log = (lab.EVIDENCE/'load45.log').read_text()
    assert 'Reservation transaction rolled back:' not in log, 'unexpected retry-policy event'
    assert all(value not in log for value in set(fixtures.values())|security.Session.sensitive)
    assert len(re.findall(r'reservation_request request_id=',log)) == 8+(summary['successful_writes']==8)
    summary.update(status='PASS' if summary['strict_expected_counts_met'] else 'COMPLETE_WITH_HTTP_FAILURES',all_downstream_calls=stub.calls,retry_policy_events=0,sensitive_literals_absent=True,app_stub_stopped=True)
    checkpoint()
    print(json.dumps({'status':summary['status'],'counts':summary['status_counts'],'conservation':summary['state_before_shortage'],'measured_seconds':summary['measured_seconds'],'ninth':summary['ninth_outside_measurement'],'app_stub_stopped':True}))

if __name__=='__main__':
    run()
