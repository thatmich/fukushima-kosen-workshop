"""Exercise the real HTTP routes against isolated SQLite databases and prepared bundles."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import uuid

from fastapi.testclient import TestClient
from server.app import create_app, score

ROOT = Path(__file__).resolve().parents[1]
TOKEN = 'test-instructor-password-only'


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.private = Path(self.tmp.name)
        for name in ('benchmark.json', 'hidden.zip'):
            shutil.copyfile(ROOT / 'private' / name, self.private / name)
        self.now = 1000.0
        self.app = create_app(private=self.private, admin_token=TOKEN, clock=lambda: self.now,
                              public_url='https://fire.example.org')
        self.client = TestClient(self.app)
        self.data = self.app.state.workshop.benchmark
        self.headers = {'Authorization': 'Bearer ' + TOKEN}

    def control(self, action, **kwargs):
        response = self.client.post('/api/admin/control', json=dict(action=action, **kwargs), headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def join(self, name='Student', team='Team', team_code=''):
        response = self.client.post('/api/join', json=dict(name=name, team=team, team_code=team_code))
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def payload(self, person, split='visible', predictions=None):
        data = self.data[split]
        return dict(name=person['name'], team=person['team'], student_code=person['student_code'],
                    request_id=str(uuid.uuid4()), version=self.data['version'], split=split,
                    ids=data['ids'], predictions=data['labels'] if predictions is None else predictions)

    def send(self, payload, expected=200):
        response = self.client.post('/api/submit', json=payload)
        self.assertEqual(response.status_code, expected, response.text)
        return response.json()

    def test_scoring_formula(self):
        self.assertEqual(score([1,1,1,1,0], [1,1,1,1,1])['score'], 25)
        self.assertEqual(score([1,0], [1,1])['score'], 0)

    def test_registration_identity_and_capacity(self):
        a = self.join('  学生１  ', '炎')
        self.assertEqual(a['name'], '学生1')
        restored = self.client.post('/api/me', json={'student_code': a['student_code']}).json()
        self.assertEqual(restored, a)
        for code in ('', '間違い'):
            self.assertEqual(self.client.post('/api/join', json=dict(name='B', team='炎', team_code=code)).status_code, 403)
        self.assertEqual(self.client.post('/api/join', json=dict(name='学生1', team='炎', team_code=a['team_code'])).status_code, 409)
        self.join('B', '炎', a['team_code']); self.join('C', '炎', a['team_code'])
        self.assertEqual(self.client.post('/api/join', json=dict(name='D', team='炎', team_code=a['team_code'])).status_code, 409)
        self.assertEqual(self.client.post('/api/join', json=dict(name=' ', team='Other')).status_code, 422)

    def test_private_routes_and_admin_auth(self):
        self.assertEqual(self.client.get('/api/hidden').status_code, 403)
        for path in ('/private/hidden.zip', '/private/benchmark.json', '/private/admin-token.txt',
                     '/assets/hidden.zip', '/assets/benchmark.json', '/static/../private/hidden.zip',
                     '/static/%2e%2e/private/hidden.zip', '/docs', '/openapi.json'):
            self.assertEqual(self.client.get(path).status_code, 404, path)
        for path in ('/api/admin/overview', '/api/admin/submissions.csv'):
            self.assertEqual(self.client.get(path).status_code, 401)
        self.assertEqual(self.client.post('/api/admin/control', json={'action':'reveal'}).status_code, 401)
        book = self.client.get('/notebook.ipynb').json()
        source = '\n'.join(''.join(c['source']) for c in book['cells'])
        self.assertIn('SERVER_URL = "https://fire.example.org"', source)
        self.assertIn('BUNDLE_URL = "https://fire.example.org/assets/workshop.zip"', source)
        for secret in (TOKEN, 'benchmark.json', 'hidden_sha256'):
            self.assertNotIn(secret, source)
        self.assertEqual(self.client.get('/assets/workshop.zip').content, (ROOT/'public/data/workshop.zip').read_bytes())

    def test_deadline_retry_validation_and_failures(self):
        a = self.join()
        body = self.payload(a)
        self.send(body, 409)
        self.control('start', visible_seconds=30)
        self.send({**body, 'student_code':'wrong'}, 401)
        self.send({**body, 'name':'someone else'}, 403)
        self.send({**body, 'version':'wrong'}, 422)
        self.send({**body, 'ids':list(reversed(body['ids']))}, 422)
        for values in ([True]*72, [2]*72, [1]*71, ['1']*72):
            self.send({**body, 'predictions':values}, 422)
        bad = [0]*72
        result = self.send({**body, 'predictions':bad})
        self.assertEqual(result['score'], 0)
        self.assertEqual(len(result['failures']), sum(self.data['visible']['labels']))
        self.assertTrue(all(r['actual']==1 and r['predicted']==0 for r in result['failures']))
        self.send(self.payload(a), 429)
        self.now += 10
        perfect = self.payload(a)
        self.assertEqual(self.send(perfect)['score'], 100)
        self.now = 1030
        self.send(self.payload(a), 409)
        self.assertTrue(self.send(perfect)['duplicate'])
        self.send({**perfect, 'predictions':bad}, 409)
        self.assertEqual(self.client.post('/api/join', json=dict(name='Late',team='Late')).status_code, 409)
        response = self.client.post('/api/join', content='x'*20001, headers={'Content-Type':'application/json'})
        self.assertEqual(response.status_code, 413)

    def test_team_sizes_one_to_three(self):
        solo = self.join('Solo', team='Solo team')
        d1 = self.join('Duo1', team='Duo team'); d2 = self.join('Duo2', team='Duo team', team_code=d1['team_code'])
        t1 = self.join('Trio1', team='Trio team')
        t2 = self.join('Trio2', team='Trio team', team_code=t1['team_code'])
        t3 = self.join('Trio3', team='Trio team', team_code=t1['team_code'])
        self.assertEqual(self.client.post('/api/join', json=dict(name='Fourth', team='Trio team', team_code=t1['team_code'])).status_code, 409)
        self.control('start')
        labels = self.data['visible']['labels']
        half = labels.copy()
        ones = [i for i, v in enumerate(labels) if v == 1]
        for i in ones[:len(ones)//2]:
            half[i] = 0
        half_score = self.send(self.payload(d2, predictions=half))['score']
        self.send(self.payload(solo)); self.send(self.payload(d1))
        self.send(self.payload(t1)); self.send(self.payload(t2, predictions=half))
        teams = {t['team']: t for t in self.client.get('/api/leaderboard').json()['teams']}
        self.assertEqual(teams['Solo team']['score'], 100)                      # solo: own best
        self.assertAlmostEqual(teams['Duo team']['score'], (100 + half_score) / 2)  # duo: mean of two
        self.assertAlmostEqual(teams['Trio team']['score'], half_score)          # trio: middle of 100, half, 0
        self.assertEqual((teams['Solo team']['members'], teams['Solo team']['submitted']), (1, 1))
        self.assertEqual((teams['Duo team']['members'], teams['Duo team']['submitted']), (2, 2))
        self.assertEqual((teams['Trio team']['members'], teams['Trio team']['submitted']), (3, 2))

    def test_hidden_finalization_medians_persistence_and_reset(self):
        a = self.join('A'); b = self.join('B', team_code=a['team_code']); c = self.join('C', team_code=a['team_code'])
        self.control('start')
        self.send(self.payload(a))
        # Trio: median of the three registered members; B and C have not submitted yet.
        self.assertEqual(self.client.get('/api/leaderboard').json()['teams'][0]['score'], 0)
        self.send(self.payload(b))
        self.assertEqual(self.client.get('/api/leaderboard').json()['teams'][0]['score'], 100)
        self.control('reveal', hidden_seconds=30)
        self.assertEqual(self.client.get('/api/hidden').status_code, 200)
        self.send(self.payload(c), 409)
        labels = self.data['hidden']['labels']
        first = self.send(self.payload(a, 'hidden', [0]*len(labels)))
        self.assertNotIn('score', first); self.assertNotIn('failures', first)
        self.assertEqual(self.client.post('/api/admin/control', json={'action':'finalize'}, headers=self.headers).status_code, 409)
        self.now += 10
        self.send(self.payload(a, 'hidden'))
        reduced = labels.copy(); reduced[reduced.index(1)] = 0
        self.send(self.payload(b, 'hidden', reduced))
        self.assertEqual(self.client.get('/api/leaderboard').json()['split'], 'visible')
        self.now += 20
        self.send(self.payload(c, 'hidden'), 409)
        self.assertEqual(self.client.get('/api/leaderboard').json()['split'], 'visible')
        board = self.control('finalize')['board']
        self.assertEqual(board['split'], 'hidden')
        self.assertAlmostEqual(board['teams'][0]['score'], 100*14/15)
        self.assertEqual(board['individual'][0]['score'], 100)
        reopened = TestClient(create_app(private=self.private, admin_token=TOKEN, clock=lambda:self.now))
        self.assertEqual(reopened.get('/api/leaderboard').json(), board)
        self.assertEqual(self.control('finalize')['board'], board)
        self.control('new_session')
        self.assertEqual(self.client.get('/api/hidden').status_code, 403)
        self.assertEqual(self.client.get('/api/leaderboard').json()['individual'], [])
        self.assertEqual(self.client.post('/api/me', json={'student_code':a['student_code']}).status_code, 401)
        with self.app.state.workshop.connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM submissions').fetchone()[0], 5)
        self.assertEqual(self.client.get('/api/admin/overview', headers=self.headers).json()['sessions'], 2)

    def test_csv_export_and_no_public_credentials(self):
        a = self.join('=Student', '+Team')
        self.control('start'); self.send(self.payload(a))
        csv = self.client.get('/api/admin/submissions.csv', headers=self.headers).text
        self.assertIn("'=Student", csv); self.assertIn("'+Team", csv)
        board = self.client.get('/api/leaderboard').text
        for secret in (a['student_code'], a['team_code'], TOKEN):
            self.assertNotIn(secret, board); self.assertNotIn(secret, csv)

    def test_class_sized_submission_burst(self):
        students = [self.join(f'Student {i}', f'Team {i}') for i in range(40)]
        self.control('start')
        with ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(lambda p: self.client.post('/api/submit', json=self.payload(p)).status_code, students))
        self.assertEqual(results, [200]*40)
        board = self.client.get('/api/leaderboard').json()
        self.assertEqual(len(board['individual']),40)
        self.assertTrue(all(p['submitted'] and p['score']==100 and p['rank']==1 for p in board['individual']))
        with self.app.state.workshop.connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM submissions').fetchone()[0],40)

    def test_concurrent_team_join_capacity(self):
        a = self.join('A')
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda i: self.client.post('/api/join', json=dict(name=f'B{i}', team=a['team'], team_code=a['team_code'])).status_code, range(6)))
        self.assertEqual(results.count(200),2)
        self.assertEqual(results.count(409),4)


if __name__ == '__main__':
    unittest.main()
