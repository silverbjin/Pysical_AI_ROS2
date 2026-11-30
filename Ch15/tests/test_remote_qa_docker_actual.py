"""Actual hosted Linux Docker metadata fixture, no pulls and no ROS launch.

This test is intentionally separate from WSL/Owner acceptance. It creates
an empty fixture image and a stopped container on the ephemeral CI daemon.
"""
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
import remote_qa_container_contract as c
import remote_qa_guest_ownership as o


def run(args, data=None):
    return subprocess.run([*o.DOCKER, *args], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=30, check=True).stdout.decode("utf-8")


class ActualDockerMetadata(unittest.TestCase):
    def test_actual_create_inspect_remove_without_start_or_pull(self):
        rid=uuid.uuid4().hex
        tag="ch15-rqa-ci-fixture:"+rid
        cid=None
        image_id=None
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w") as tar:
            data=b"fixture only"
            entry=tarfile.TarInfo("fixture.txt")
            entry.size=len(data)
            tar.addfile(entry,io.BytesIO(data))
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            diag=root/"diag";diag.mkdir()
            out=root/"out";out.mkdir()
            try:
                run(["image","import","-",tag],buf.getvalue())
                image_id=run(["image","inspect","--format","{{.Id}}",tag]).strip()
                engine=run(["info","--format","{{.ID}}"]).strip()
                with patch.object(c,"IMAGE",tag):
                    p=c.plan(rid,"plain",engine,image_id,str(diag),str(out),1000,1000)
                    cid=c.parse_created_id(run(c.create_argv(p)[len(o.DOCKER):]))
                    raw=json.loads(run(["container","inspect",cid]))
                    self.assertEqual(len(raw),1)
                    receipt=c.inspect_receipt(p,cid,run(["info","--format","{{.ID}}"]).strip(),raw[0])
                    self.assertEqual(receipt["status"],"created")
                    before=o.observe_docker(rid)
                    self.assertEqual(before["request"],[cid])
                    self.assertNotIn(cid,before["active"])
                    args=c.lifecycle_argv(receipt,receipt,"remove")
                    run(args[len(o.DOCKER):])
                    cid=None
                    after=o.observe_docker(rid)
                    self.assertEqual(after["request"],[])
                    print("RQA_ACTUAL_DOCKER_METADATA_PASS started=false pulled=false owner=false")
            finally:
                # This is an ephemeral hosted CI fixture only. Exact IDs
                # from this test's successful create/import; never broad prune.
                if cid is not None:
                    run(["container","rm",cid])
                if image_id is not None:
                    run(["image","rm",tag])


if __name__=="__main__":
    unittest.main()
