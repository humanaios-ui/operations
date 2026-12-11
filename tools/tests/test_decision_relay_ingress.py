"""Offline relay ingress regression; no external service or real credentials."""
import base64
import hashlib
import hmac
import http.client
import importlib.util
import json
import socket
import threading
import tempfile
import subprocess
import os
import sys
import time
import unittest
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / "tools" / "decision_relay.py"
spec = importlib.util.spec_from_file_location("relay_ingress_fixture", SOURCE)
relay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(relay)
CANDIDATE = "synthetic pinned candidate\n"
PIN = hashlib.sha256(CANDIDATE.encode()).hexdigest()

class LocalFixtureTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.src=self.root/"source"
        self.out=self.root/"output"
        self.rel="z1-inbox/sample.md"
        self.file=self.src/self.rel
        self.file.parent.mkdir(parents=True)
        self.file.write_bytes(b"synthetic fixture\n")
        self.store=relay.LocalStore(str(self.out),str(self.src))

    def test_read_leaves_output_untouched(self):
        self.assertEqual(self.store.get(self.rel),("synthetic fixture\n","local"))
        self.assertFalse(self.out.exists())

    def test_write_preserves_source_and_reads_overlay(self):
        self.store.put(self.rel,"updated fixture\n","synthetic")
        self.assertEqual(self.file.read_bytes(),b"synthetic fixture\n")
        self.assertEqual(self.store.get(self.rel),("updated fixture\n","local"))

    def test_crlf_fixture_refused_without_copy(self):
        self.file.write_bytes(b"synthetic fixture\r\n")
        with self.assertRaisesRegex(ValueError,"LF line endings"):
            self.store.get(self.rel)
        self.assertFalse(self.out.exists())

    def test_non_fixture_path_refused(self):
        with self.assertRaisesRegex(ValueError,"outside fixture scope"):
            self.store.get("README.md")
        self.assertFalse(self.out.exists())

    def test_linked_fixture_refused(self):
        linked=self.src/"z1-inbox"/"linked.md"
        linked.symlink_to(self.file)
        with self.assertRaisesRegex(ValueError,"fixture links"):
            self.store.get("z1-inbox/linked.md")
        self.assertFalse(self.out.exists())

    def test_standalone_inputs_and_dry_listener_held(self):
        for argv,dry in ((["--input","unused.json"],"0"),(["--input","unused.json"],"1"),([],"1")):
            with self.subTest(argv=argv,dry=dry):
                env={"PATH":os.defpath,"DRY_RUN":dry}
                p=subprocess.run([sys.executable,str(SOURCE),*argv],
                    cwd=self.root,env=env,capture_output=True,text=True,timeout=5)
                self.assertNotEqual(p.returncode,0)
                self.assertIn("held pending fixture qualification",p.stderr)
                self.assertFalse(self.out.exists())

class IngressTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        def land(d, *, expected_candidate_sha256=None):
            relay.require_candidate_pin(CANDIDATE, expected_candidate_sha256)
            self.calls.append("decide")
            return {"authority_effect": "NONE"}
        def task(d):
            self.calls.append("task")
            return {"status": "OPEN", "authority_effect": "NONE"}
        def assist(d):
            self.calls.append("assist")
            return {"by": "Z1", "authority_effect": "NONE"}
        self.config = patch.multiple(
            relay, DRY=True, SECRET="assist-fixture", BASIC_USER="night",
            BASIC_PASS="", DRY_TASK_SECRET="task-fixture",
            DRY_DECIDE_SECRET="decide-fixture", DRY_HEAD="a"*40,
            REPO="humanaios-ui/operations", SEEN={}, NONCE_LIMIT=4096,
            BODY_TIMEOUT=0.25, land=land, task=task, assist=assist,
        )
        self.config.start()
        self.addCleanup(self.config.stop)
        self.srv = HTTPServer(("127.0.0.1", 0), relay.H)
        self.thread = threading.Thread(target=self.srv.serve_forever,
                                       kwargs={"poll_interval": 0.01}, daemon=True)
        self.thread.start()
    def tearDown(self):
        self.srv.shutdown()
        self.thread.join()
        self.srv.server_close()
    def data(self, **kw):
        return {"epoch":time.time(),"nonce":"nonce-fixed-01","repo":relay.REPO,
                "head":relay.DRY_HEAD,"id":"d1","candidate_sha256":PIN, **kw}
    def post(self, path="/task", body=None, key=None, sig=None, extra=()):
        if body is None:
            body = json.dumps(self.data()).encode()
        if key is None:
            key = {"/task":relay.DRY_TASK_SECRET,"/decide":relay.DRY_DECIDE_SECRET,
                   "/assist":relay.SECRET}.get(path, relay.SECRET)
        if sig is None:
            sig = relay.dry_signature(key,path,body)
        c = http.client.HTTPConnection("127.0.0.1",self.srv.server_port,timeout=2)
        try:
            c.putrequest("POST",path)
            c.putheader("Content-Type","application/json")
            c.putheader("Content-Length",str(len(body)))
            c.putheader("X-Sig",sig)
            for k,v in extra:
                c.putheader(k,v)
            c.endheaders(body)
            r = c.getresponse()
            data = r.read()
            return r.status, json.loads(data) if r.getheader("Content-Type")=="application/json" else data
        finally:
            c.close()
    def raw(self, request, shut=True):
        with socket.create_connection(("127.0.0.1",self.srv.server_port),timeout=2) as s:
            s.sendall(request)
            if shut:
                s.shutdown(socket.SHUT_WR)
            data = b""
            while True:
                part = s.recv(65536)
                if not part:
                    break
                data += part
            return int(data.split(b" ",2)[1])
    def with_data(self, **kw):
        return json.dumps(self.data(**kw)).encode()
    def test_basic_transport(self):
        relay.BASIC_PASS="fixture-password"
        enc=lambda value:"Basic "+base64.b64encode(value).decode()
        self.assertTrue(relay.basic_ok(enc(b"night:fixture-password")))
        for invalid in (enc(b"night:wrong"),enc(b"other:fixture-password"),
                        enc(b"night"),"Basic ###","Basic "+chr(233),
                        enc(b"night:fixture-password")+"!","Basic "+"A"*2048):
            self.assertFalse(relay.basic_ok(invalid))
        self.assertEqual(self.post()[0],401)
        self.assertEqual(self.calls,[])
        self.assertEqual(self.post(extra=[("Authorization",enc(b"night:fixture-password"))])[0],200)
    def test_valid_task(self):
        self.assertEqual(self.post()[0],200)
        self.assertEqual(self.calls,["task"])
    def test_valid_decide(self):
        self.assertEqual(self.post("/decide")[0],200)
        self.assertEqual(self.calls,["decide"])
    def test_valid_assist(self):
        self.assertEqual(self.post("/assist")[0],200)
        self.assertEqual(self.calls,["assist"])
    def test_live_hold_even_valid(self):
        relay.DRY=False
        for p in relay.DRY_ROUTES:
            self.assertEqual(self.post(p),(503,{"status":"REFUSED","why":"trusted authorization unavailable"}))
        self.assertEqual(self.calls,[])
    def test_legacy_mac_refused(self):
        b=self.with_data()
        self.assertEqual(self.post(body=b,sig=hmac.new(relay.DRY_TASK_SECRET.encode(),b,hashlib.sha256).hexdigest())[0],401)
        self.assertEqual(self.calls,[])
    def test_task_key_cannot_decide(self):
        self.assertEqual(self.post("/decide",key=relay.DRY_TASK_SECRET)[0],401)
        self.assertEqual(self.calls,[])
    def test_wrong_path_bound(self):
        b=self.with_data()
        self.assertEqual(self.post("/decide",body=b,sig=relay.dry_signature(relay.DRY_DECIDE_SECRET,"/task",b))[0],401)
    def test_changed_body_refused(self):
        b=self.with_data()
        self.assertEqual(self.post(body=b+b" ",sig=relay.dry_signature(relay.DRY_TASK_SECRET,"/task",b))[0],401)
    def test_shared_route_key_refused(self):
        relay.DRY_DECIDE_SECRET=relay.DRY_TASK_SECRET
        self.assertEqual(self.post()[0],503)
    def test_unconfigured_key(self):
        relay.DRY_TASK_SECRET=""
        self.assertEqual(self.post()[0],503)
    def test_head_mismatch(self):
        self.assertEqual(self.post(body=self.with_data(head="b"*40))[0],403)
    def test_repo_mismatch(self):
        self.assertEqual(self.post(body=self.with_data(repo="other/repo"))[0],403)
    def test_missing_scope_pin(self):
        relay.DRY_HEAD=""
        self.assertEqual(self.post()[0],503)
    def test_candidate_changed(self):
        self.assertEqual(self.post("/decide",body=self.with_data(candidate_sha256="b"*64))[0],409)
        self.assertEqual(self.calls,[])
    def test_candidate_pin_missing(self):
        d=self.data()
        del d["candidate_sha256"]
        self.assertEqual(self.post("/decide",body=json.dumps(d).encode())[0],400)
    def test_decision_id(self):
        self.assertEqual(self.post("/decide",body=self.with_data(id="../../main"))[0],400)
    def test_replay(self):
        self.assertEqual(self.post()[0],200)
        self.assertEqual(self.post()[0],409)
        self.assertEqual(self.calls,["task"])
    def test_nonce_missing(self):
        self.assertEqual(self.post(body=self.with_data(nonce=None))[0],400)
    def test_nonce_type(self):
        self.assertEqual(self.post(body=self.with_data(nonce=[]))[0],400)
    def test_stale(self):
        self.assertEqual(self.post(body=self.with_data(epoch=time.time()-301))[0],401)
    def test_future(self):
        self.assertEqual(self.post(body=self.with_data(epoch=time.time()+301))[0],401)
    def test_boolean_time(self):
        self.assertEqual(self.post(body=self.with_data(epoch=True))[0],401)
    def test_nonfinite_time(self):
        self.assertEqual(self.post(body=self.with_data(epoch=float("nan")))[0],400)
    def test_invalid_json(self):
        self.assertEqual(self.post(body=b"{")[0],400)
    def test_nonobject_json(self):
        self.assertEqual(self.post(body=b"[]")[0],400)
    def test_duplicate_json(self):
        self.assertEqual(self.post(body=b'{"epoch":1,"epoch":2}')[0],400)
    def test_invalid_utf8(self):
        self.assertEqual(self.post(body=b"\xff")[0],400)
    def test_oversize(self):
        self.assertEqual(self.post(body=b"a"*(relay.MAX_BODY+1))[0],413)
    def test_duplicate_length(self):
        self.assertEqual(self.post(extra=[("Content-Length","0")])[0],400)
    def test_chunked(self):
        self.assertEqual(self.post(extra=[("Transfer-Encoding","chunked")])[0],400)
    def test_duplicate_signature(self):
        self.assertEqual(self.post(extra=[("X-Sig","0"*64)])[0],401)
    def test_duplicate_auth(self):
        self.assertEqual(self.post(extra=[("Authorization","Basic abc"),("Authorization","Basic xyz")])[0],400)
    def test_duplicate_content_type(self):
        self.assertEqual(self.post(extra=[("Content-Type","application/json")])[0],415)
    def test_missing_length(self):
        self.assertEqual(self.raw(b"POST /task HTTP/1.0\r\nContent-Type: application/json\r\n\r\n"),400)
    def test_negative_length(self):
        self.assertEqual(self.raw(b"POST /task HTTP/1.0\r\nContent-Type: application/json\r\nContent-Length: -1\r\n\r\n"),400)
    def test_truncated(self):
        self.assertEqual(self.raw(b"POST /task HTTP/1.0\r\nContent-Type: application/json\r\nContent-Length: 4\r\n\r\nx"),400)
    def test_body_deadline(self):
        self.assertEqual(self.raw(b"POST /task HTTP/1.0\r\nContent-Type: application/json\r\nContent-Length: 4\r\n\r\nx",shut=False),408)
    def test_unknown_route(self):
        self.assertEqual(self.post("/ratify")[0],404)
    def test_query_route_refused(self):
        self.assertEqual(self.post("/task?x=1")[0],404)
    def test_bounded_replay(self):
        relay.NONCE_LIMIT=1
        self.assertEqual(self.post()[0],200)
        self.assertEqual(self.post(body=self.with_data(nonce="nonce-other-02"))[0],503)
    def test_expired_nonce_pruned(self):
        relay.SEEN[("/task","old")]=time.time()-1
        self.assertEqual(self.post()[0],200)
        self.assertNotIn(("/task","old"),relay.SEEN)
    def test_no_action_on_refusal(self):
        self.assertEqual(self.post(sig="0"*64)[0],401)
        self.assertEqual(self.calls,[])

if __name__ == "__main__":
    unittest.main(verbosity=2)
