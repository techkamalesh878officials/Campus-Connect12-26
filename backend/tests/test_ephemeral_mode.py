import json
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import sys
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
RUN = r'''
import json
from concurrent.futures import ThreadPoolExecutor
from app import app, store, supabase, LOCAL_EPHEMERAL
c=app.test_client()
assert LOCAL_EPHEMERAL and supabase is None
health=c.get('/api/health').get_json(); assert health['server_instance_id']==store.instance_id
assert c.get('/api/users').status_code==200 and len(c.get('/api/users').get_json()['users'])==6
events=c.get('/api/events').get_json()['events']; assert len(events)==4
assert c.options('/api/users').status_code==204
assert c.options('/api/registrations').headers['Access-Control-Allow-Origin']=='http://localhost:5173'
event='30000000-0000-4000-8000-000000000001'; student='10000000-0000-4000-8000-000000000003'
assert c.post('/api/registrations',json={'event_id':event,'user_id':student}).status_code==201
assert c.post('/api/registrations',json={'event_id':event,'user_id':student}).status_code==409
assert c.delete(f'/api/registrations/{event}?user_id={student}').status_code==200
full='30000000-0000-4000-8000-000000000002'
for uid in ['10000000-0000-4000-8000-000000000002','10000000-0000-4000-8000-000000000003']:
 assert c.post('/api/registrations',json={'event_id':full,'user_id':uid}).status_code==201
assert c.post('/api/registrations',json={'event_id':full,'user_id':'10000000-0000-4000-8000-000000000004'}).status_code==409
closed='30000000-0000-4000-8000-000000000004'
assert c.post('/api/registrations',json={'event_id':closed,'user_id':student}).status_code==409
owner='20000000-0000-4000-8000-000000000001'
created=c.post('/api/events',json={'organizer_id':owner,'title':'Test event','capacity':2}); assert created.status_code==201
eid=created.get_json()['event']['id']
assert c.patch(f'/api/events/{eid}',json={'organizer_id':owner,'title':'Edited event','capacity':2,'status':'closed'}).status_code==200
assert c.get(f'/api/events/{eid}/registrations?organizer_id={owner}').get_json()['count']==0
assert c.delete(f'/api/events/{eid}',json={'organizer_id':owner}).status_code==200
assert c.get(f'/api/events/{eid}').status_code==404
assert c.post('/api/events',json={'organizer_id':owner,'title':'  ','capacity':0}).status_code==400
assert c.delete(f'/api/registrations/{event}?user_id={student}').status_code==404
assert c.get('/api/health').headers['Access-Control-Allow-Origin']=='http://localhost:5173'
parallel_event='30000000-0000-4000-8000-000000000003'; parallel_user='10000000-0000-4000-8000-000000000004'
with ThreadPoolExecutor(max_workers=2) as pool:
 results=list(pool.map(lambda _: store.join(parallel_event,parallel_user)[1], range(2)))
assert sorted(results,key=str)==sorted([None,'duplicate'],key=str)
assert store.log_path.exists() and 'POST' in store.log_path.read_text(encoding='utf-8')
print(json.dumps({'instance':store.instance_id,'directory':str(store.directory),'database':str(store.database_path),'log':str(store.log_path),'tests':'ok'}))
'''


class EphemeralModeTests(unittest.TestCase):
    def setUp(self):
        self.env = os.environ.copy()
        for name in ('SUPABASE_URL', 'SUPABASE_PUBLISHABLE_KEY', 'SUPABASE_KEY'):
            self.env.pop(name, None)
        self.env.update({'LOCAL_EPHEMERAL': '1', 'PYTHON_DOTENV_DISABLED': '1', 'PYTHONPATH': str(BACKEND)})

    def test_local_workflows_and_shutdown_cleanup_without_supabase_credentials(self):
        result = subprocess.run([sys.executable, '-c', RUN], cwd=BACKEND, env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(next(line for line in result.stdout.splitlines() if line.startswith('{')))
        for path in ('directory', 'database', 'log'):
            self.assertFalse(Path(payload[path]).exists(), f"{path} remained after shutdown; subprocess output: {result.stdout}")

    def test_startup_removes_stale_instance_files(self):
        from tempfile import gettempdir
        stale = Path(gettempdir()) / 'campusconnect-ephemeral' / 'instance-stale-test'
        stale.mkdir(parents=True, exist_ok=True)
        (stale / 'instance.json').write_text('{"pid": 2147483647}', encoding='utf-8')
        result = subprocess.run([sys.executable, '-c', "from app import store; print(store.directory)"], cwd=BACKEND, env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(stale.exists())
        current = Path(result.stdout.strip().splitlines()[-1])
        self.assertFalse(current.exists(), 'atexit should remove the fresh instance directory')


if __name__ == '__main__':
    unittest.main()
