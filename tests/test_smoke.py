from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from smoke import finish_rpc


class RpcShutdown(unittest.TestCase):
    def test_eof_drains_output_and_waits_for_worker_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stderr = root / "stderr"
            worker_done = root / "worker-done"
            source = '''
import subprocess, sys
worker = subprocess.Popen([sys.executable, "-c", "import pathlib, sys; sys.stdin.read(); pathlib.Path(sys.argv[1]).write_text('done')", sys.argv[1]], stdin=subprocess.PIPE)
print("ready", flush=True)
sys.stdin.read()
print("x" * 262144, flush=True)
worker.stdin.close()
worker.wait()
'''
            with stderr.open("w") as errors, subprocess.Popen(
                [sys.executable, "-c", source, str(worker_done)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors,
                text=True, start_new_session=True,
            ) as process:
                self.assertEqual(process.stdout.readline().strip(), "ready")
                finish_rpc(process, stderr)
                self.assertEqual(worker_done.read_text(), "done")
                self.assertEqual(process.returncode, 0)

    def test_nonzero_shutdown_fails_with_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            stderr = Path(tmp) / "stderr"
            with stderr.open("w") as errors, subprocess.Popen(
                [sys.executable, "-c", "import sys; sys.stdin.read(); print('shutdown broke', file=sys.stderr); sys.exit(7)"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors,
                text=True, start_new_session=True,
            ) as process:
                with self.assertRaisesRegex(AssertionError, "shutdown broke"):
                    finish_rpc(process, stderr)
                self.assertEqual(process.returncode, 7)

    def test_shutdown_timeout_kills_the_private_process_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            stderr = Path(tmp) / "stderr"
            source = '''
import subprocess, sys
worker = subprocess.Popen([sys.executable, "-c", "import sys; print('worker-ready', flush=True); sys.stdin.read()"], stdin=subprocess.PIPE)
print("ready", flush=True)
sys.stdin.read()
worker.wait()
'''
            with stderr.open("w") as errors, subprocess.Popen(
                [sys.executable, "-c", source],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors,
                text=True, start_new_session=True,
            ) as process:
                self.assertEqual({process.stdout.readline().strip(), process.stdout.readline().strip()}, {"ready", "worker-ready"})
                with self.assertRaisesRegex(AssertionError, "RPC shutdown timed out"):
                    finish_rpc(process, stderr)
                self.assertEqual(process.returncode, -signal.SIGKILL)


if __name__ == "__main__":
    unittest.main()
