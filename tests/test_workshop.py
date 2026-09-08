import base64
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import time
import unittest
import zipfile
import nbformat
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from evaluate import load

class WorkshopTest(unittest.TestCase):
    def test_public_private_boundary(self):
        ids={}
        for name,path,expected in [('public',ROOT/'public/data/workshop.zip',172),('hidden',ROOT/'private/hidden.zip',30)]:
            with zipfile.ZipFile(path) as z:
                index=json.loads(z.read('index.json'))
                self.assertEqual(len(index['images']),expected)
                self.assertEqual(len(z.namelist()),expected+2)
                self.assertFalse(any('label' in n.lower() for n in z.namelist()))
                for row in index['images']:self.assertEqual(set(row),{'id','file','split','boxes'})
                vectors=np.load(io.BytesIO(z.read('embeddings.npy')),allow_pickle=False)
                self.assertEqual(vectors.shape,(expected,10,384))
                np.testing.assert_allclose(np.linalg.norm(vectors,axis=-1),1,atol=2e-6)
                ids[name]={r['id'] for r in index['images']}
                for row in index['images']:self.assertIn(row['file'],z.namelist())
        self.assertFalse(ids['public'] & ids['hidden'])
        book=nbformat.read(ROOT/'public/fire_challenge.ipynb',as_version=4)
        nbformat.validate(book)
        for cell in book.cells:
            if cell.cell_type=='code':self.assertEqual(cell.outputs,[]);self.assertIsNone(cell.execution_count)
        selected=json.loads((ROOT/'private/selected.json').read_text())
        self.assertEqual(len({r['key'] for r in selected}),202)
        group_splits={}
        for r in selected:group_splits.setdefault(r['group'],set()).add(r['split'])
        self.assertTrue(all(len(s)==1 for s in group_splits.values()))

    def test_run_all_and_submission_contract(self):
        book=nbformat.read(ROOT/'public/fire_challenge.ipynb',as_version=4)
        os.environ['WORKSHOP_BUNDLE']=str(ROOT/'public/data/workshop.zip')
        ns={};started=time.perf_counter()
        with contextlib.redirect_stdout(io.StringIO()):
            for cell in book.cells:
                if cell.cell_type=='code':exec(compile(cell.source,'student-cell','exec'),ns)
        elapsed=time.perf_counter()-started
        self.assertLess(elapsed,30)
        print(f'Fresh namespace Run all, local bundle: {elapsed:.2f}s (network/Colab not included).')
        self.assertEqual(ns['fire_gallery'],[])
        self.assertEqual(ns['not_fire_gallery'],[])
        image_id=ns['visible_ids'][0]
        self.assertFalse(ns['gallery_predict'](image_id))
        self.assertIsInstance(ns['predict'](image_id,ns['images'][image_id]),bool)
        ns['NAME']='A';ns['TEAM']='T';ns['STUDENT_CODE']='code';captured=[]
        def server_request(body=None,action='status'):
            if action=='hidden':
                raw=(ROOT/'private/hidden.zip').read_bytes()
                return dict(zip_base64=base64.b64encode(raw).decode(),sha256=hashlib.sha256(raw).hexdigest())
            captured.append(body)
            return {'accepted':True,'split':body['split'],'message':'Saved'}
        ns['server_request']=server_request
        ns['predict']=lambda image_id,frame:np.int64(1)
        with contextlib.redirect_stdout(io.StringIO()):
            ns['submit']('A','T');ns['send_pending']()
        self.assertEqual(captured[0]['request_id'],captured[1]['request_id'])
        self.assertEqual(captured[0]['ids'],ns['visible_ids'])
        self.assertTrue(all(type(x)==int for x in captured[0]['predictions']))
        ns['predict']=lambda image_id,frame:.8
        with self.assertRaises(ValueError):ns['submit']('A','T')
        with contextlib.redirect_stdout(io.StringIO()):ns['use_hidden_set']();ns['use_hidden_set']()
        self.assertEqual(ns['active_split'],'hidden');self.assertEqual(len(ns['active_ids']),30)
        self.assertEqual(len(ns['vectors']),202)
        self.assertEqual(len(ns['rows']),202)
        ns['fire_gallery']=[ns['pool_ids'][0]];ns['not_fire_gallery']=[ns['pool_ids'][0]]
        with self.assertRaises(ValueError):ns['gallery_predict'](image_id)
        ns['not_fire_gallery']=[image_id]
        with self.assertRaises(ValueError):ns['gallery_predict'](image_id)

if __name__=='__main__':unittest.main()
