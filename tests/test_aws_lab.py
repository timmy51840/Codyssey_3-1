"""aws-lab.sh를 모의 AWS(moto)에서 처음부터 끝까지 실행합니다.

실제 AWS에는 접속하지 않습니다. aws, bash, moto가 없으면 건너뜁니다.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.util import find_spec
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "aws-lab.sh"
READY = os.name == "posix" and shutil.which("aws") and find_spec("moto") and find_spec("flask")
MY_IP, NEW_IP = "8.8.4.4", "1.0.0.1"
AMI = {
    "ami_id": "ami-0123456789abcdef0", "name": "ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-20261201",
    "owner_id": "099720109477", "public": True, "state": "available", "architecture": "x86_64",
    "virtualization_type": "hvm", "root_device_name": "/dev/sda1", "root_device_type": "ebs", "description": "test",
    "image_type": "machine", "platform": None, "hypervisor": "xen", "sriov": "simple", "creation_date": "2026-12-01T00:00:00.000Z",
}


class FakeCloudTrail(BaseHTTPRequestHandler):
    """moto에 없는 LookupEvents 대신 정해 둔 이벤트를 돌려줍니다."""

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        instance = request["LookupAttributes"][0]["AttributeValue"]
        resources = [
            {"ResourceType": "AWS::EC2::SecurityGroup", "ResourceName": "sg-1"},
            {"ResourceType": "AWS::EC2::Instance", "ResourceName": instance},
        ]
        events = [
            {"EventName": name, "EventTime": 1798700000 + i, "Username": "practice-user", "Resources": resources}
            for i, name in enumerate(("TerminateInstances", "StopInstances", "RunInstances"))
        ]
        data = json.dumps({"Events": events}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/x-amz-json-1.1")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@unittest.skipUnless(READY, "aws CLI와 moto[server]가 필요합니다")
class AwsLabTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, True)
        (self.home / "amis.json").write_text(json.dumps([AMI]))
        port = free_port()
        trail = HTTPServer(("127.0.0.1", 0), FakeCloudTrail)
        threading.Thread(target=trail.serve_forever, daemon=True).start()
        self.addCleanup(trail.server_close)
        self.addCleanup(trail.shutdown)
        self.env = {
            "PATH": os.environ["PATH"], "HOME": str(self.home), "LANG": "C.UTF-8",
            "AWS_ACCESS_KEY_ID": "testing", "AWS_SECRET_ACCESS_KEY": "testing", "AWS_REGION": "ap-northeast-2",
            "AWS_ENDPOINT_URL": f"http://127.0.0.1:{port}",
            "AWS_ENDPOINT_URL_CLOUDTRAIL": f"http://127.0.0.1:{trail.server_port}",
        }
        server = subprocess.Popen(
            [sys.executable, "-m", "moto.server", "-H", "127.0.0.1", "-p", str(port)],
            env={**os.environ, "MOTO_AMIS_PATH": str(self.home / "amis.json")},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.addCleanup(server.wait)
        self.addCleanup(server.terminate)
        for _ in range(100):
            with socket.socket() as sock:
                if sock.connect_ex(("127.0.0.1", port)) == 0:
                    return
            time.sleep(0.1)
        self.fail("moto 서버가 시작되지 않았습니다")

    def aws(self, *args):
        result = subprocess.run(["aws", *args, "--output", "json"], env=self.env, capture_output=True, text=True, check=True)
        return json.loads(result.stdout or "null")

    def lab(self, *args, answer="", code=0):
        result = subprocess.run(["bash", str(SCRIPT), *args], env=self.env, input=answer, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn(MY_IP, result.stdout)
        self.assertNotIn(NEW_IP, result.stdout)
        return result.stdout

    def test_whole_lab(self):
        self.assertIn("키 페어", self.lab("create", MY_IP, code=1))
        self.aws("ec2", "create-key-pair", "--key-name", "codyssey-3-1-key")
        self.assertIn("공유기 안쪽", subprocess.run(
            ["bash", str(SCRIPT), "create", "192.168.0.5"], env=self.env, capture_output=True, text=True).stderr)

        created = self.lab("create", MY_IP)
        self.assertIn("<MY_IP>/32", created)
        instance = self.aws("ec2", "describe-instances")["Reservations"][0]["Instances"][0]
        self.assertEqual(instance["InstanceType"], "t3.micro")
        self.assertIn(instance["InstanceId"], created)
        volumes = self.aws("ec2", "describe-volumes")["Volumes"]
        self.assertEqual([(v["Size"], v["VolumeType"]) for v in volumes], [(8, "gp3")])
        self.assertIn(volumes[0]["VolumeId"], created)
        self.assertIn("이미 있습니다", self.lab("create", MY_IP, code=1))

        self.lab("allow-ip", NEW_IP)
        group = self.aws("ec2", "describe-security-groups", "--group-names", "codyssey-3-1-sg")["SecurityGroups"][0]
        self.assertEqual([(p["FromPort"], p["ToPort"], [r["CidrIp"] for r in p["IpRanges"]]) for p in group["IpPermissions"]],
                         [(22, 22, [f"{NEW_IP}/32"])])

        restarted = self.lab("restart")
        self.assertIn("stopped", restarted)
        self.assertIn("[3/3] 다시 켠 뒤", restarted)

        self.assertIn("아무것도 지우지 않았습니다", self.lab("cleanup", answer="no\n", code=1))
        self.assertEqual(len(self.aws("ec2", "describe-volumes")["Volumes"]), 1)
        self.lab("cleanup", answer=instance["InstanceId"] + "\n")
        self.assertEqual(self.aws("ec2", "describe-instances")["Reservations"][0]["Instances"][0]["State"]["Name"], "terminated")
        self.assertEqual(self.aws("ec2", "describe-volumes")["Volumes"], [])
        self.assertEqual(self.aws("ec2", "describe-key-pairs")["KeyPairs"], [])
        names = [g["GroupName"] for g in self.aws("ec2", "describe-security-groups")["SecurityGroups"]]
        self.assertNotIn("codyssey-3-1-sg", names)

        events = self.lab("events")
        self.assertIn("RunInstances", events)
        self.assertIn("TerminateInstances", events)
        self.assertNotIn("StopInstances", events)
        self.assertIn(instance["InstanceId"], events)
        self.assertNotIn(MY_IP, (self.home / "codyssey-3-1.log").read_text())


if __name__ == "__main__":
    unittest.main()
