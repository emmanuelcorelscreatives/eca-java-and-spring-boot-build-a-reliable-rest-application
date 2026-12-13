#!/usr/bin/env python3
"""Defensive session/role/ownership worksheet runner for the private PostgreSQL lab."""
import http.cookiejar
import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
import verify as lab

import os
import re
lab.DATABASE = os.environ.get('INVENTORY_TEST_RELIABILITY_DB', 'inventory_reliability')
if not re.fullmatch(r'[a-z][a-z0-9_]{0,62}', lab.DATABASE):
    raise ValueError('Invalid private test database name')


class Session:
    # Retain values only in process memory for a scoped no-log check.
    sensitive = set()
    def __init__(self, origin, label):
        self.origin = origin
        self.label = label
        self.jar = http.cookiejar.CookieJar()
        self.client = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                                   urllib.request.HTTPCookieProcessor(self.jar))

    def request(self, path, expected, *, data=None, headers=None, method=None):
        request = urllib.request.Request(self.origin + path, data=data, headers=headers or {}, method=method)
        try:
            response = self.client.open(request, timeout=6)
        except urllib.error.HTTPError as rejected:
            response = rejected
        with response:
            body = response.read()
            output = json.loads(body) if body and 'application/json' in response.headers.get('Content-Type', '') else None
            # Evidence never includes login data, cookies, token bodies or response headers.
            with (lab.EVIDENCE / 'session-checks.jsonl').open('a') as log:
                print(json.dumps({'actor': self.label, 'method': request.get_method(), 'path': path,
                                  'status': response.status}), file=log)
            assert response.status == expected, (self.label, path, response.status, expected)
            return output, response.headers

    def csrf(self):
        token = self.request('/csrf', 200)[0]
        self.sensitive.add(token['token'])
        return token

    def login(self, username, password):
        token = self.csrf()
        old_id = next(c.value for c in self.jar if c.name == 'JSESSIONID')
        data = urllib.parse.urlencode({'username': username, 'password': password,
                                       token['parameter']: token['token']}).encode()
        _, headers = self.request('/login', 204, data=data, headers={'Content-Type': 'application/x-www-form-urlencoded'})
        cookie = ';'.join(headers.get_all('Set-Cookie') or []).lower()
        assert 'httponly' in cookie and 'samesite=strict' in cookie
        new_id = next(c.value for c in self.jar if c.name == 'JSESSIONID')
        self.sensitive.update((old_id, new_id))
        assert old_id != new_id, 'authenticated session must have a rotated ID'
        assert self.request('/session', 200)[0] == {'user': username}
        return self.csrf()


def run():
    assert lab.sql('SHOW listen_addresses') == ''
    assert lab.sql('SELECT inet_server_addr() IS NULL') == 't'
    prior = lab.history()
    assert prior in ('1,2,3', '1,2,3,4')
    legacy = lab.sql("SELECT count(*) FROM reservation WHERE customer_id='local-learner'")
    legacy_keys = lab.sql('SELECT count(*) FROM reservation_request' if prior == '1,2,3' else
                          "SELECT count(*) FROM reservation_request WHERE customer_id='local-learner'")
    suffix = secrets.token_hex(4)
    sku = 'SESSION-' + suffix
    fixture = {f'LAB_{name.upper()}_PASSWORD': secrets.token_urlsafe(24) for name in ['alice', 'bob', 'operator']}
    with lab.app('secured', '--spring.profiles.active=postgres,secured', extra_env=fixture) as origin:
        assert lab.history() == '1,2,3,4'
        assert lab.sql("SELECT count(*) FROM reservation WHERE customer_id='local-learner'") == legacy
        assert lab.sql("SELECT count(*) FROM reservation_request WHERE customer_id='local-learner'") == legacy_keys
        # This is one standalone synthetic fixture; migrated historical rows stay untouched.
        lab.sql(f"INSERT INTO inventory_item(sku, available_quantity) VALUES ('{sku}', 5)")
        anon, alice, bob, op = [Session(origin, name) for name in ['anonymous', 'alice', 'bob', 'operator']]
        anon.request('/session', 401)
        anon.request('/api/inventory/' + sku, 401)
        token = anon.csrf()
        anon.request('/login', 401, data=urllib.parse.urlencode({'username':'alice', 'password':secrets.token_urlsafe(24),
            token['parameter']:token['token']}).encode(), headers={'Content-Type':'application/x-www-form-urlencoded'})
        a_token = alice.login('alice', fixture['LAB_ALICE_PASSWORD'])
        b_token = bob.login('bob', fixture['LAB_BOB_PASSWORD'])
        o_token = op.login('operator', fixture['LAB_OPERATOR_PASSWORD'])
        payload = json.dumps({'sku': sku, 'quantity': 2}).encode()
        key = 'lesson31-' + suffix
        base = {'Content-Type': 'application/json', 'Idempotency-Key': key}
        a_headers = base | {a_token['header']: a_token['token']}
        b_headers = base | {b_token['header']: b_token['token']}
        alice.request('/api/inventory/' + sku, 200)
        alice.request('/api/inventory', 403)
        alice.request('/api/operator/inventory', 403)
        op.request('/api/operator/inventory', 200)
        op.request('/api/reservations', 403, data=payload, headers=base | {o_token['header']:o_token['token']})
        alice.request('/api/reservations', 403, data=payload, headers=base)
        _, cors_headers = alice.request('/api/reservations', 403, method='OPTIONS', headers={
            'Origin':'http://127.0.0.1:1', 'Access-Control-Request-Method':'POST'})
        assert 'Access-Control-Allow-Origin' not in cors_headers
        invalid = json.dumps({'sku':sku,'quantity':0}).encode()
        alice.request('/api/reservations', 400, data=invalid, headers=a_headers)
        assert lab.sql(f"SELECT available_quantity FROM inventory_item WHERE sku='{sku}'") == '5'
        original, a_response = alice.request('/api/reservations', 201, data=payload, headers=a_headers)
        a_location = a_response['Location']
        assert a_location == f"/api/reservations/{original['id']}"
        assert alice.request(a_location, 200)[0] == original
        bob.request(a_location, 404)
        assert op.request(a_location, 200)[0] == original
        replay, replay_headers = alice.request('/api/reservations', 201, data=payload, headers=a_headers)
        assert replay == original and replay_headers['Location'] == a_location
        alice.request('/api/reservations', 409, data=json.dumps({'sku':sku,'quantity':1}).encode(), headers=a_headers)
        bob_row, _ = bob.request('/api/reservations', 201, data=payload, headers=b_headers)
        assert bob_row['id'] != original['id']
        alice.request(f"/api/reservations/{bob_row['id']}", 404)
        final = lab.sql(f"""SELECT available_quantity || ':' || count(r.id) || ':' || count(a.id) || ':' || count(k.reservation_id)
            FROM inventory_item i JOIN reservation r ON r.inventory_item_id=i.id
            JOIN audit_event a ON a.reservation_id=r.id JOIN reservation_request k ON k.reservation_id=r.id
            WHERE i.sku='{sku}' GROUP BY i.id""")
        assert final == '1:2:2:2'
        assert lab.sql(f"SELECT string_agg(customer_id, ',' ORDER BY customer_id) FROM reservation_request WHERE request_key='{key}'") == 'alice,bob'
        alice.request('/logout', 204, data=b'', headers={a_token['header']:a_token['token']})
        alice.request('/session', 401)
        op.request('/actuator/env', 403)
    log = (lab.EVIDENCE / 'secured.log').read_text()
    assert all(secret not in log for secret in set(fixture.values()) | Session.sensitive), 'fixture secret, cookie or token appeared in application log'
    print('PASS: migration preserves legacy rows, session rotation/logout, role/ownership, scoped keys, CSRF/CORS/validation, redacted evidence')


if __name__ == '__main__':
    if sys.flags.optimize or not lab.JAR.is_file():
        sys.exit('Build the opt-in jar and run without Python -O')
    run()
