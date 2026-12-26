"""Exercise the real local-manager HTTP API without a graphical desktop."""
import http.client as http_client
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

from .desktop import Manager, action_allowed, server


class DesktopTests(unittest.TestCase):
    def test_scopes(self):
        expected={'none':{'always'},'game':{'always','connected','game','local','localgame'},
                  'offline':{'always','connected','local','offline'},'remote':{'always','connected','game','remote'}}
        for kind, allowed in expected.items():
            for scope in ('always','connected','game','local','offline','localgame','remote'):
                self.assertEqual(action_allowed(scope,kind),scope in allowed)

    def test_configure_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Manager(tmp);d.client=Mock();d.kind='game'
            with self.assertRaises(ValueError):d.perform('configure',{'preset':'human-like'})
            with self.assertRaises(ValueError):d.perform('configure',{'preset':'human-like','game_stopped':True,'telemetry':True})
            d.client.action.assert_not_called()
            d.client.overview.return_value={'status':{},'history':{}}
            d.perform('configure',{'preset':'human-like','game_stopped':True,'telemetry':True,'players_informed':True})
            d.client.action.assert_called_once_with('configure',confirmed=True,preset='human-like',telemetry=True)

    def test_training_offline_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Manager(tmp)
            for kind in ('game','remote','none'):
                d.kind=kind
                with self.assertRaises(ValueError):d.start('train',{})
            d.kind='offline';d.client=Mock()
            with self.assertRaises(ValueError):d.perform('train',{})
            d.client.run.assert_not_called()

    def test_http_session_and_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            http,state,token=server(root/'workspace')
            worker=threading.Thread(target=http.serve_forever,daemon=True);worker.start()
            origin=f'http://127.0.0.1:{http.server_port}'
            def request(path,body=None,auth=True,origin_header=origin,host=None):
                headers={}
                if auth:headers['Authorization']='Bearer '+token
                if origin_header is not None:headers['Origin']=origin_header
                if host:headers['Host']=host
                if body is not None:headers['Content-Type']='application/json'
                conn=http_client.HTTPConnection('127.0.0.1',http.server_port,timeout=5)
                try:
                    conn.request('POST' if body is not None else 'GET',path,json.dumps(body) if body is not None else None,headers)
                    r=conn.getresponse();return r.status,r.read().decode()
                finally:conn.close()
            try:
                status,html=request('/',auth=False)
                self.assertEqual(status,200)
                for page in ('overview','game','learning','analytics','servers','setup','activity'):
                    self.assertIn('id="'+page+'"',html)
                    self.assertIn('data-page="'+page+'"',html)
                self.assertEqual(request('/desktop.css',auth=False)[0],200)
                self.assertEqual(request('/desktop.js',auth=False)[0],200)
                self.assertEqual(request('/api/desktop/state',auth=False)[0],401)
                self.assertEqual(request('/api/desktop/state',host='example.com')[0],403)
                self.assertEqual(request('/api/desktop/action',{'action':'offline','args':{}},origin_header='https://example.com')[0],403)
                self.assertEqual(request('/api/desktop/action',{'action':'offline','args':{}},origin_header=None)[0],403)
                self.assertEqual(request('/api/desktop/browse',{'path':str(root),'kind':'directory'},auth=False)[0],401)
                self.assertEqual(request('/api/desktop/browse',{'path':str(root),'kind':'directory'})[0],200)
                self.assertEqual(request('/api/desktop/action',{'action':'deploy','args':{}})[0],400)
                self.assertEqual(request('/api/desktop/action',{'action':'offline','args':{'workspace':str(root/'workspace')}})[0],202)
                for _ in range(100):
                    info=json.loads(request('/api/desktop/state')[1])
                    if not info['active']:break
                    time.sleep(.1)
                self.assertTrue(info['last']['ok'],info)
                self.assertEqual(info['kind'],'offline')
                self.assertTrue((root/'workspace'/'manager.json').is_file())
                self.assertEqual(request('/api/desktop/action',{'action':'configure','args':{'preset':'human-like','game_stopped':True}})[0],400)
                self.assertEqual(request('/api/desktop/stop',{})[0],200)
                worker.join(5);self.assertFalse(worker.is_alive())
            finally:
                if worker.is_alive():http.shutdown()
                http.server_close();state.close()


if __name__=='__main__':
    unittest.main()
