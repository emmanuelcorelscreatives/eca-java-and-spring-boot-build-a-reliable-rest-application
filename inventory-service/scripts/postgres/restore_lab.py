#!/usr/bin/env python3
"""One bounded logical restore/cutoff rehearsal on two fresh owned Unix DBs."""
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
import subprocess
from contextlib import contextmanager


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def run():
    assert not sys.flags.optimize and os.getuid() != 0
    assert os.environ.get('INVENTORY_RESTORE_NEW_OWNED_CLUSTER') == 'confirmed'
    database = os.environ.get('INVENTORY_TEST_RELIABILITY_DB', '')
    assert re.fullmatch(r'course18_capsrc_[a-f0-9]{16}', database)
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
    os.umask(0o077)
    assert len(sys.argv) == 2
    evidence_parent = Path(sys.argv[1]).resolve().parent.stat()
    assert evidence_parent.st_uid == os.getuid() and not evidence_parent.st_mode & 0o077
    import reliability as ref
    import security_lab as security

    lab = ref.lab
    # Fixed child settings: do not inherit arbitrary Java, Spring or libpq overrides.
    # Retain the learner-selected local tool/JDK path and optional private loader path.
    tool_env = {k: os.environ[k] for k in ('PATH', 'JAVA_HOME', 'LD_LIBRARY_PATH') if k in os.environ}
    lab.PG_ENV = tool_env | {'LANG': 'C', 'PGCONNECT_TIMEOUT': '5',
                             'PGOPTIONS': '-c statement_timeout=5000 -c lock_timeout=3000'}
    lab.APP_ENV = tool_env | {'LANG': 'C', 'HOME': str(lab.EVIDENCE), 'TMPDIR': str(lab.EVIDENCE),
                             'JAVA_TOOL_OPTIONS': java_options, 'INVENTORY_PG_SOCKET': str(socket),
                             'INVENTORY_PG_USER': 'learner'}
    assert shutil.disk_usage(lab.EVIDENCE).free >= 1024**3
    jar_sha = hashlib.sha256(lab.JAR.read_bytes()).hexdigest()
    assert jar_sha == '9417a4b90f9efbeace01e96ba13e3e15c5b817f5cb10354901dac595656ceb58'
    source = database
    target = os.environ.get('INVENTORY_RESTORE_TARGET_DB', '')
    assert re.fullmatch(r'course18_caprestore_[a-f0-9]{16}', target) and target != source
    E = lab.EVIDENCE
    result = {'status': 'INCOMPLETE', 'source': source, 'target': target, 'jar_sha256': jar_sha,
              'scope': 'R owner logical rehearsal only, not independent capstone or artifact rollback',
              'writes_started': [], 'writes_completed': [], 'phases': [], 'stub_ports': [],
              'phase_in_progress': 'guards', 'guarded_databases': []}

    def record():
        receipt = E/'restore-results.json'
        temp = receipt.with_suffix('.tmp')
        temp.write_text(json.dumps(result, indent=2)+'\n')
        temp.replace(receipt)

    def begin(name):
        result['phase_in_progress'] = name
        record()

    def phase(name):
        result['phases'].append(name)
        record()

    def select(db):
        assert db in (source, target)
        lab.DATABASE = db

    def guard(db, empty=False):
        select(db)
        assert lab.sql('SELECT current_database()') == db
        assert lab.sql('SHOW listen_addresses') == ''
        assert lab.sql('SELECT inet_server_addr() IS NULL') == 't'
        assert lab.sql('SELECT current_user') == 'learner'
        assert lab.sql('SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()') == 'learner'
        assert lab.sql("SELECT count(*) FROM pg_stat_activity WHERE backend_type='client backend' AND pid<>pg_backend_pid()") == '0'
        assert lab.sql('SHOW statement_timeout') == '5s'
        assert lab.sql('SHOW lock_timeout') == '3s'
        assert lab.sql('SHOW max_connections') == '12'
        if empty:
            assert lab.sql("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'") == '0'
            assert lab.sql("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public'") == '0'

    def snapshot(label):
        data = {}
        for table, order in [('inventory_item','id'), ('reservation','id'), ('audit_event','id'),
                             ('reservation_request','customer_id,request_key'), ('flyway_schema_history','installed_rank')]:
            value = ("to_jsonb(t)-'request_key' || jsonb_build_object('request_key_sha256',"
                     "encode(sha256(convert_to(request_key,'UTF8')),'hex'))") if table == 'reservation_request' else 'to_jsonb(t)'
            data[table] = json.loads(lab.sql(f"SELECT coalesce(jsonb_agg(row_data ORDER BY {order}),'[]'::jsonb) FROM (SELECT {value} AS row_data,{order} FROM {table} t) ordered"))
        data['sequences'] = {}
        names = lab.sql("SELECT sequencename FROM pg_sequences WHERE schemaname='public' ORDER BY sequencename").splitlines()
        assert names == ['audit_event_id_seq', 'inventory_item_id_seq', 'reservation_id_seq']
        for name in names:
            data['sequences'][name] = lab.sql(f'SELECT last_value::text ||\':\' || is_called::text FROM {name}')
        for name, query in {
            'constraints': """SELECT c.relname,k.conname,pg_get_constraintdef(k.oid)
                FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid
                JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public'
                ORDER BY c.relname,k.conname""",
            'indexes': """SELECT tablename,indexname,indexdef FROM pg_indexes
                WHERE schemaname='public' ORDER BY tablename,indexname""",
            'sequence_settings': """SELECT sequencename,data_type,start_value,min_value,max_value,
                increment_by,cycle,cache_size FROM pg_sequences WHERE schemaname='public' ORDER BY sequencename""",
        }.items():
            data[name] = lab.sql(query).splitlines()
        (E/f'{label}.json').write_text(json.dumps(data,indent=2)+'\n')
        return data

    def conserved(stock, quantities):
        expected = len(quantities)
        assert lab.sql('SELECT count(*) FROM inventory_item') == '1'
        assert lab.sql(f"SELECT available_quantity::text || ':' || version FROM inventory_item WHERE sku='CAP-RESTORE'") == f'{stock}:{expected}'
        for table in ('reservation', 'audit_event', 'reservation_request'):
            assert lab.sql(f'SELECT count(*) FROM {table}') == str(expected)
        assert lab.sql('SELECT coalesce(sum(requested_quantity),0) FROM reservation') == str(sum(quantities))
        assert lab.sql("""SELECT count(*) FROM reservation r JOIN inventory_item i ON i.id=r.inventory_item_id
            JOIN audit_event a ON a.reservation_id=r.id AND a.event_type='CREATED'
            JOIN reservation_request k ON k.reservation_id=r.id AND k.customer_id=r.customer_id
            WHERE i.sku='CAP-RESTORE' AND r.customer_id='alice' AND k.sku=i.sku
            AND k.quantity=r.requested_quantity""") == str(expected)
        assert lab.history() == '1,2,3,4'

    fixtures = {f'LAB_{role}_PASSWORD': secrets.token_urlsafe(24) for role in ('ALICE', 'BOB', 'OPERATOR')}
    keys = {label: secrets.token_hex(24) for label in ('B0', 'B1', 'target-new')}
    assert len(set(keys.values())) == 3
    private = {*fixtures.values(), *keys.values()}

    def exact_link(label, body):
        digest = hashlib.sha256(keys[label].encode()).hexdigest()
        assert lab.sql(f"""SELECT count(*) FROM reservation r
            JOIN inventory_item i ON i.id=r.inventory_item_id
            JOIN audit_event a ON a.reservation_id=r.id AND a.event_type='CREATED'
            JOIN reservation_request k ON k.reservation_id=r.id AND k.customer_id=r.customer_id
            WHERE r.id={body['id']} AND r.customer_id='alice' AND i.sku='CAP-RESTORE'
            AND r.requested_quantity={body['quantity']} AND k.sku=i.sku AND k.quantity=r.requested_quantity
            AND encode(sha256(convert_to(k.request_key,'UTF8')),'hex')='{digest}'""") == '1'
        result.setdefault('exact_links', []).append({'step': label, 'id':body['id'],
            'quantity':body['quantity'], 'key_sha256':digest, 'database':lab.DATABASE})
        record()

    def retained_B0(before, after):
        for table in ('reservation', 'audit_event', 'reservation_request'):
            assert len(after[table]) == len(before[table])+1
            assert all(row in after[table] for row in before[table])
        for field in ('flyway_schema_history','constraints','indexes','sequence_settings'):
            assert after[field] == before[field]

    anon = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    @contextmanager
    def runtime(db, label):
        select(db)
        with ThreadingHTTPServer(('127.0.0.1', 0), ref.Dependency) as stub:
            stub.guard = threading.Lock()
            stub.mode, stub.calls = 'ready', 0
            result['stub_ports'].append(stub.server_port)
            worker = threading.Thread(target=stub.serve_forever, daemon=True)
            worker.start()
            try:
                baseline = exchange(f'http://127.0.0.1:{stub.server_port}', anon, '/ready', label+'-stub', bound=2, empty=True)
                assert baseline['status'] == 200 and stub.calls == 1
                with lab.app(label, '--spring.profiles.active=postgres,secured,readiness,correlation',
                             '--inventory.lock-mode=pessimistic',
                             f'--inventory.dependency-url=http://127.0.0.1:{stub.server_port}/ready', extra_env=fixtures) as origin:
                    health(origin, label, stub)
                    alice = security.Session(origin, 'alice')
                    alice.client.add_handler(NoRedirect())
                    csrf = alice.login('alice', fixtures['LAB_ALICE_PASSWORD'])
                    yield origin, alice, csrf, stub
            finally:
                stub.shutdown()
                worker.join(timeout=3)
                assert not worker.is_alive()
                result.setdefault('stubs', {})[label] = {'calls': stub.calls, 'stopped': True}
                record()

    def exchange(origin, client, path, label, *, qty=None, csrf=None, bound=8, empty=False):
        row = {'step':label, 'database': lab.DATABASE, 'method': 'POST' if qty else 'GET', 'path':path}
        headers = {}
        payload = None
        if qty:
            headers = {'Content-Type':'application/json', csrf['header']:csrf['token'], 'Idempotency-Key':keys[label]}
            payload = json.dumps({'sku':'CAP-RESTORE','quantity':qty}).encode()
            result['writes_started'].append(label)
            record()
        start = time.monotonic()
        try:
            request = urllib.request.Request(origin+path, data=payload, headers=headers)
            try:
                response = client.open(request,timeout=bound)
            except urllib.error.HTTPError as error:
                response = error
            with response:
                row.update(status=response.status, location=response.headers.get('Location'), request_id=response.headers.get('X-Request-Id'))
                raw = response.read(4097)
                assert len(raw) <= 4096
                row['body'] = None if empty and not raw else json.loads(raw)
            return row
        except Exception as error:
            row['error_type'] = type(error).__name__
            raise
        finally:
            row['elapsed_seconds'] = time.monotonic()-start
            text = json.dumps(row)
            echo = any(value in text for value in private | security.Session.sensitive)
            if echo:
                text = json.dumps({'step':label, 'status':row.get('status'), 'error_type':'sensitive_echo'})
            with (E/'http-observations.jsonl').open('a') as out:
                print(text,file=out)
            if echo and 'error_type' not in row:
                raise ValueError('Sensitive echo not retained; stop')

    def health(origin, label, stub):
        for group, expected_calls in (('liveness',0), ('readiness',1)):
            before = stub.calls
            row = exchange(origin,anon,'/actuator/health/'+group,label+'-'+group)
            result.setdefault('health_stub_deltas', {})[row['step']] = stub.calls - before
            record()
            assert row['status']==200 and row['body']=={'status':'UP'}
            assert stub.calls-before == expected_calls

    def write(origin, alice, csrf, label, qty, stub):
        before = stub.calls
        row = exchange(origin,alice.client,'/api/reservations',label,qty=qty,csrf=csrf)
        assert row['status']==201 and stub.calls-before==1, 'Unexpected write: stop, no replay'
        body = row['body']
        assert type(body['id']) is int and body['id']>0
        assert body == {'id':body['id'],'sku':'CAP-RESTORE','quantity':qty}
        assert row['location']==f"/api/reservations/{body['id']}"
        assert str(uuid.UUID(row['request_id'],version=4))==row['request_id']
        result['writes_completed'].append({'step':label,'id':body['id'],'request_id':row['request_id'],
                                           'outcome':'canonical_201_observed'})
        record()
        read = exchange(origin,alice.client,row['location'],label+'-read')
        assert read['status']==200 and read['body']==body
        exact_link(label, body)
        return body

    def tool(args, label, database_role, timeout=60):
        start = time.monotonic()
        row = {'step':label, 'argv':args, 'database_role':database_role, 'timeout_seconds':timeout,
               'exit':None, 'outcome':'STARTED'}
        result.setdefault('tools',[]).append(row)
        record()
        try:
            with (E/f'{label}.stdout').open('wb') as out, (E/f'{label}.stderr').open('wb') as err:
                done = subprocess.run(args,env=lab.PG_ENV,stdout=out,stderr=err,timeout=timeout)
            row['exit']=done.returncode
            row['outcome']='EXIT_OK' if not done.returncode else 'EXIT_NONZERO'
            done.check_returncode()
        except subprocess.TimeoutExpired:
            row['outcome']='TIMED_OUT_NO_SUCCESS_PROOF'
            raise
        except OSError:
            row['outcome']='OS_ERROR_NO_SUCCESS_PROOF'
            raise
        finally:
            row['elapsed_seconds']=time.monotonic()-start
            record()

    archive = E/'B0.dump'
    try:
        for db in (source,target):
            guard(db,empty=True)
            result['guarded_databases'].append(db)
        phase('owned-distinct-empty-guards-pass')
        begin('source-B0')
        with runtime(source,'source-b0') as (origin, alice, csrf, stub):
            lab.sql("INSERT INTO inventory_item(sku,available_quantity) VALUES ('CAP-RESTORE',5)")
            b0row = write(origin,alice,csrf,'B0',2,stub)
            conserved(3,[2])
        guard(source)
        b0 = snapshot('B0-source')
        assert {k['request_key_sha256'] for k in b0['reservation_request']} == {hashlib.sha256(keys['B0'].encode()).hexdigest()}
        phase('B0-committed-source-app-quiesced')
        begin('backup-and-list')
        assert not archive.exists()
        conn = ['-w','-h',str(socket.parent),'-p','5432','-U','learner']
        tool(['pg_dump',*conn,'-d',source,'-Fc','--no-owner','-f',str(archive)],'dump-B0','source')
        result['archive_sha256']=hashlib.sha256(archive.read_bytes()).hexdigest()
        (E/'B0.dump.sha256').write_text(result['archive_sha256']+'  B0.dump\n')
        tool(['pg_restore','--list',str(archive)],'archive-list','archive-only')
        listing=(E/'archive-list.stdout').read_text()
        # Expected TOC data entries for this fixture, not an arbitrary archive validator.
        tables = {'flyway_schema_history','inventory_item','reservation','audit_event','reservation_request'}
        sequences = set(b0['sequences'])
        for kind,names in (('TABLE',tables),('TABLE DATA',tables),('SEQUENCE',sequences),('SEQUENCE SET',sequences)):
            pattern = rf'^\d+; \d+ \d+ {kind} public (\w+) learner\s*$'
            observed = re.findall(pattern, listing, re.M)
            assert sorted(observed) == sorted(names), kind
        result['expected_TOC_entries_verified'] = True
        assert snapshot('source-after-dump')==b0
        phase('dump-checksum-inventory-pass')
        begin('source-B1')
        with runtime(source,'source-b1') as (origin, alice, csrf, stub):
            assert snapshot('source-restart-before-B1')==b0
            b1row = write(origin,alice,csrf,'B1',1,stub)
            assert b1row['id']>b0row['id']
            conserved(2,[2,1])
        guard(source)
        b1=snapshot('B1-source-preserved')
        retained_B0(b0, b1)
        assert {k['request_key_sha256'] for k in b1['reservation_request']} == {
            hashlib.sha256(keys[label].encode()).hexdigest() for label in ('B0','B1')}
        result['cutoff']={'B0_id':b0row['id'],'post_backup_B1_id':b1row['id'],
                          'post_backup_key_sha256':hashlib.sha256(keys['B1'].encode()).hexdigest(),
                          'decision':'B1 intentionally excluded from B0 archive; preserve source and reconcile, never blind replay'}
        phase('known-post-backup-B1-preserved')
        begin('target-restore')
        guard(target,empty=True)
        assert hashlib.sha256(archive.read_bytes()).hexdigest()==result['archive_sha256']
        tool(['pg_restore',*conn,'-d',target,'--exit-on-error','--no-owner','--no-privileges',
              '--single-transaction',str(archive)],'restore-B0','target')
        restored=snapshot('target-restored-B0')
        assert restored==b0, 'Exact full row/history/checksum/sequence comparison failed'
        conserved(3,[2])
        result['exact_B0_comparison']=True
        assert all(r['id']!=b1row['id'] for r in restored['reservation'])
        phase('target-exact-B0-not-B1-pass')
        begin('restored-service')
        with runtime(target,'target-restored') as (origin,alice,csrf,stub):
            flyway = (E/'target-restored.log').read_text()
            for marker in ('Successfully validated 4 migrations', 'Current version of schema \"public\": 4',
                           'Schema \"public\" is up to date. No migration necessary.'):
                assert marker in flyway
            result['target_flyway_validation_no_migration'] = True
            assert snapshot('target-after-startup')==b0, 'Flyway/history/data changed at startup'
            retained=exchange(origin,alice.client,f"/api/reservations/{b0row['id']}",'restored-retained-read')
            assert retained['status']==200 and retained['body']==b0row
            exact_link('B0', b0row)
            newrow=write(origin,alice,csrf,'target-new',1,stub)
            assert newrow['id']>b0row['id']
            conserved(2,[2,1])
        guard(target)
        final=snapshot('target-after-new-write')
        retained_B0(b0, final)
        # Same numeric ID as absent B1 may be allocated in a different DB; never identify by ID alone.
        assert {k['request_key_sha256'] for k in final['reservation_request']} == {
            hashlib.sha256(keys[label].encode()).hexdigest() for label in ('B0','target-new')}
        guard(source)
        assert snapshot('source-final-still-B1')==b1
        assert hashlib.sha256(archive.read_bytes()).hexdigest()==result['archive_sha256']
        assert all(data['calls']==3 for data in result['stubs'].values())
        assert all('Reservation transaction rolled back:' not in (E/f'{label}.log').read_text()
                   for label in ('source-b0','source-b1','target-restored'))
        trace_rows=[]
        for label in ('source-b0','source-b1','target-restored'):
            output=(E/f'{label}.log').read_text()
            assert all(value not in output for value in private|security.Session.sensitive)
            events=re.findall(r'reservation_request request_id=(\S+) route=reservation_create status=(\d+) dependency=([A-Z]+) elapsed_ms=(\d+)$',output,re.M)
            assert len(events)==1 and events[0][1:3]==('201','NONE')
            trace_rows+=events
        assert {r[0] for r in trace_rows}=={r['request_id'] for r in result['writes_completed']}
        assert len({r[0] for r in trace_rows})==3
        result.update(status='PASS', phase_in_progress='complete', source_B1_preserved=True, archive_unchanged=True,
                      exact_history_rows_checksums_sequences=True, scoped_sensitive_literals_absent=True,
                      trace_events=trace_rows, own_apps_stopped=True)
        phase('restored-read-new-write-and-source-preservation-pass')
    except BaseException as error:
        result.update(status='INCOMPLETE', failure_type=type(error).__name__, failure_database=lab.DATABASE)
        completed = {row['step'] for row in result['writes_completed']}
        result['unresolved_writes'] = sorted(set(result['writes_started']) - completed)
        record()
        # Only previously ownership-checked databases; independent read-only receipts, no replay.
        result['failure_readbacks'] = {}
        for role, db in (('source', source), ('target', target)):
            if db not in result['guarded_databases']:
                continue
            try:
                guard(db)
                names = lab.sql("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename").splitlines()
                entry = {'public_tables':names}
                if set(names) == {'inventory_item','reservation','audit_event','reservation_request','flyway_schema_history'}:
                    snapshot(f'failure-{role}')
                    entry['snapshot'] = f'failure-{role}.json'
                result['failure_readbacks'][role] = entry
            except Exception as read_error:
                result['failure_readbacks'][role] = {'status':'unavailable','error_type':type(read_error).__name__}
        # A finite marker check is still meaningful if we reached app startup on a failed run.
        logs = list(E.glob('source-*.log')) + list(E.glob('target-*.log'))
        if logs:
            result['scoped_sensitive_literals_absent'] = all(
                all(value not in log.read_text() for value in private | security.Session.sensitive) for log in logs)
        raise
    finally:
        record()
    print('PASS R: B0 dump/list/exact restore, preserved source B1 cutoff, restored read/new write; owned apps/stubs stopped')


if __name__ == '__main__':
    run()
