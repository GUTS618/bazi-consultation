"""Disconnect a real TCP client while a blocking stand-in CLI is still running."""
from http.client import HTTPConnection
import json
import os
import socket
import subprocess
import sys
from time import monotonic, sleep

import uvicorn

from interfaces.web_api import app


def wait_until(condition, seconds=4):
    end = monotonic()+seconds
    while monotonic()<end:
        if condition():
            return True
        sleep(.05)
    return False


def test_disconnect_terminates_cli(tmp_path, monkeypatch):
    from threading import Thread
    import core.council as council

    # No prompts or birth data are sent outside this test process tree.
    suffix = ".cmd" if os.name=="nt" else ""
    cli = tmp_path / ("waiting"+suffix)
    cli.write_text((f'@echo off\n"{sys.executable}" -c "import time; time.sleep(8)"\n'
                    if os.name=="nt" else "#!/bin/sh\nsleep 8 &\nwait\n"),encoding="utf-8")
    cli.chmod(0o700)
    monkeypatch.setattr(council, "resolve_codex_bin", lambda _: str(cli))
    children = []
    original = subprocess.Popen

    def record(cmd, **options):
        process = original(cmd, **options)
        if cmd[0]==str(cli):
            children.append(process)
        return process

    monkeypatch.setattr(subprocess,"Popen",record)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="error", ws="none"))
        thread = Thread(target=server.run, kwargs={"sockets":[sock]},daemon=True)
        thread.start()
        http = HTTPConnection("127.0.0.1",sock.getsockname()[1],timeout=5)
        try:
            assert wait_until(lambda:server.started)
            headers={"Content-Type":"application/json"}
            http.request("POST","/chart/tarot?prepare=true",b'{"spread":"triangle"}',headers)
            token=json.loads(http.getresponse().read().decode("utf-8"))["ticket"]
            payload=json.dumps({"ticket":token,"mode":"fast"}).encode("utf-8")
            http.request("POST","/consult",payload,headers)
            res=http.getresponse()
            assert res.status==200 and res.readline().strip()==b"event: round1"
            assert wait_until(lambda:bool(children))
            assert children[0].poll() is None
            res.close()
            http.close()
            assert wait_until(lambda:children[0].poll() is not None, 3)
        finally:
            http.close()
            for child in children:
                if child.poll() is None:
                    council._kill_process_tree(child.pid)
            server.should_exit=True
            thread.join(6)
            assert not thread.is_alive()
