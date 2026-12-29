"""[Claude 2026-12-29] The dashboard's past runs: which are listed, how each is summed up, and that a picked run shows its
own rows. Uses made-up results folders; no build, no DAW, no network.

  python -m unittest discover -s tests/lib -p test_dashboard.py -v
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests' / 'dashboard'))
import server  # noqa: E402

A, B = 'a' * 40, 'b' * 40


def line(event, time, **fields):
    return json.dumps(dict(v=1, time=time, event=event, **fields))


def results(base, name, age, *lines):
    folder = Path(base) / name
    folder.mkdir(parents=True)
    f = folder / 'progress.jsonl'
    f.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    os.utime(f, (f.stat().st_atime, f.stat().st_mtime - age))
    return folder


def finished(day, commit, status):
    return [line('run-start', f'2026-12-{day}T09:00:00-05:00', run='all', commit=commit),
            line('test-start', f'2026-12-{day}T09:00:01-05:00', id='W-01', title='Unit tests'),
            line('test-finish', f'2026-12-{day}T09:01:00-05:00', id='W-01', status=status, counts={status: 3}, seconds=59),
            line('run-end', f'2026-12-{day}T09:02:00-05:00', run='all', status=status, counts={status: 3}, seconds=120)]


class PastRuns(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.win, self.mac = Path(temp.name) / 'win', Path(temp.name) / 'mac'
        failed = results(self.win, 'old-fail', 400, *finished(20, A, 'FAIL'))
        (failed / 'W-01.json').write_text(json.dumps(dict(id='W-01', title='Unit tests', status='FAIL', artifacts=['W-01/run.log'],
                                                          checks=[dict(id='c1', status='FAIL', detail='the old reason')])), encoding='utf-8')
        (failed / 'W-01').mkdir()
        (failed / 'W-01' / 'run.log').write_text('the old log', encoding='utf-8')
        results(self.win, 'release', 300, *finished(21, A, 'PASS'))
        results(self.mac, 'release', 300, *finished(21, A, 'FAIL'))
        results(self.win, 'cut-off', 200, line('run-start', '2026-12-22T09:00:00-05:00', run='all', commit=B))
        results(self.win, 'new', 0, line('run-prepare', '2026-12-23T09:00:00-05:00', run='all', commit=B))
        self.sources = []
        for name, base in (('win', self.win), ('mac', self.mac)):
            s = server.Source(name)
            s.base = base
            self.sources.append(s)
        self.no_github = type('NoGitHub', (), {'state': lambda self, commit: dict(runs=[], error=None)})()

    def test_list_is_newest_first_one_line_per_run_with_its_worst_result(self):
        runs = server.past_runs(self.sources)['runs']
        self.assertEqual([(r['name'], r['status'], r['machines']) for r in runs],
                         [('new', 'OPEN', ['win']), ('cut-off', 'OPEN', ['win']), ('release', 'FAIL', ['win', 'mac']), ('old-fail', 'FAIL', ['win'])])
        self.assertEqual(runs[2]['commit'], A)

    def test_a_run_being_built_hides_the_last_runs_results(self):
        state = server.snapshot(self.sources[:1], self.no_github)
        self.assertEqual(state['machines'][0]['run'], 'new')
        self.assertFalse([e for e in state['machines'][0]['events'] if e['event'].startswith('test-')])
        self.assertEqual(state['commit'], B)

    def test_prepare_writes_a_first_event_the_run_can_append_to(self):
        folder = self.win / 'asked-for'
        subprocess.run([sys.executable, str(ROOT / 'tests/lib/prepare.py'), str(folder)], check=True)
        event = json.loads((folder / 'progress.jsonl').read_text(encoding='utf-8'))
        self.assertEqual((event['v'], event['event'], event['run'], len(event['commit'])), (1, 'run-prepare', 'all', 40))

    def test_a_picked_run_shows_its_own_rows_checks_and_logs(self):
        server.Handler.sources, server.Handler.github = self.sources, self.no_github
        http = server.http.server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        get = lambda path: urllib.request.urlopen(f'http://127.0.0.1:{http.server_port}{path}').read().decode('utf-8')
        state = json.loads(get('/api/state?run=old-fail'))
        self.assertEqual([m['run'] for m in state['machines']], ['old-fail', None])   # the Mac had no such run: nothing, not its newest
        self.assertEqual(json.loads(get('/api/test?run=old-fail&machine=win&id=W-01'))['checks'][0]['detail'], 'the old reason')
        self.assertEqual(get('/file?run=old-fail&machine=win&path=W-01/run.log'), 'the old log')
        self.assertEqual(json.loads(get('/api/state'))['machines'][0]['run'], 'new')   # the live view is untouched
        for bad in ('/api/state?run=../win', '/api/state?run=a%2Fb', '/report?name=..%2Fx', '/api/state?run=$(x)'):
            with self.assertRaises(urllib.error.HTTPError) as refused:
                get(bad)
            self.assertEqual(refused.exception.code, 403, bad)
            refused.exception.close()


if __name__ == '__main__':
    unittest.main()
