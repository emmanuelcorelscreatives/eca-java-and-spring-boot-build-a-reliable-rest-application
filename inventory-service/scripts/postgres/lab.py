#!/usr/bin/env python3
"""Linux non-root disposable socket-only PostgreSQL verification; no global services.
Keeps the private cluster and logs after stopping it. Requires PG16+ server tools,
JDK21, Python3, psql, and the checked-in Maven wrapper. Does not install packages.
"""
import os
from pathlib import Path
import subprocess
import signal
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
if os.geteuid() == 0:
    sys.exit('Run as an ordinary learner account, not root; no host services will be modified.')
if sys.flags.optimize:
    sys.exit('Run Python without -O; checks must remain enabled.')
if 'JAVA_HOME' not in os.environ:
    sys.exit('Set JAVA_HOME to JDK 21 first.')
bindir = Path(os.environ.get('PG_BINDIR') or subprocess.check_output(['pg_config', '--bindir'], text=True).strip())
for tool in ['initdb', 'postgres', 'pg_ctl', 'createdb', 'psql']:
    if not (bindir / tool).is_file():
        sys.exit(f'Missing PostgreSQL tool: {bindir / tool}')
work = Path(tempfile.mkdtemp(prefix='inventory-pg-', dir=ROOT))
# PostgreSQL Unix sockaddr paths have a small OS limit; refuse, never fall back to TCP.
socket = work / 'socket'
socket.mkdir(mode=0o700)
if any(char in str(work) for char in ["'", '\n', '\r']) or len(os.fsencode(str(socket / '.s.PGSQL.5432'))) > 100:
    sys.exit(f'Repository path too long for a Unix socket: {socket}; use a shorter local checkout path.')
env = {k: v for k, v in os.environ.items() if not k.startswith(('PG', 'SPRING_', 'SERVER_', 'INVENTORY_PG_'))}
env.update(PATH=str(bindir) + os.pathsep + os.environ['PATH'], TMPDIR=str(work),
           PGHOST=str(socket), PGPORT='5432', PGUSER='learner', PGCONNECT_TIMEOUT='5',
           PGOPTIONS='-c statement_timeout=5000 -c lock_timeout=3000',
           INVENTORY_PG_VERIFY='private-socket', INVENTORY_PG_SOCKET=str(socket / '.s.PGSQL.5432'))
# The private database lives outside Maven target, so clean verify is safe.
def run(args, label, timeout=60):
    with (work / (label + '.log')).open('w') as log:
        process = subprocess.Popen([str(a) for a in args], cwd=ROOT, env=env,
                                   stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            status = process.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            # Terminate this command's process group, not other Maven or Java work.
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)
            raise
    if status:
        raise RuntimeError(f'{label} exit {status}; retain and inspect {work}')
try:
    run([bindir / 'initdb', '-D', work / 'data', '-U', 'learner', '--auth-local=trust',
         '--auth-host=reject', '--encoding=UTF8', '--no-locale'], 'initdb')
    # Unix trust is safe only inside the owner-only parent and socket directory.
    run([bindir / 'pg_ctl', '-D', work / 'data', '-l', work / 'postgres.log', '-w', '-t', '20',
         '-o', f"-c listen_addresses='' -c unix_socket_directories='{socket}' -c max_connections=12 -c shared_buffers=16MB", 'start'], 'start')
    run([sys.executable, '-B', ROOT / 'scripts/postgres/test_suite.py', work / 'suite'],
        'unified-suite', timeout=1200)
    print('PASS: unified lessons32–37 suite; see suite/suite.json for actual checks')
finally:
    if (work / 'data/postmaster.pid').exists():
        run([bindir / 'pg_ctl', '-D', work / 'data', '-m', 'fast', '-w', '-t', '20', 'stop'], 'stop')
    print(f'Private evidence/cluster retained at {work}; own PostgreSQL stopped.')
