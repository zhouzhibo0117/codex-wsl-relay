"""Run without root. Replace every system path and service call."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import subprocess

from linux import hosts


class MappingTests(unittest.TestCase):
    original = b"127.0.0.1 localhost\r\n# Leave this alone\n"
    names = ["one.example", "two.example"]

    def test_idempotent(self):
        mapped = hosts.render(self.original, self.names)
        self.assertEqual(mapped.count(hosts.TAG), 2)
        self.assertEqual(hosts.render(mapped, self.names), mapped)
        self.assertEqual(hosts.render(mapped, []), self.original)
        self.assertEqual(hosts.render(self.original, []), self.original)

    def test_conflicts(self):
        for line in (b"::1 local ONE.EXAMPLE. # custom", b"127.0.0.2 x " + hosts.TAG):
            with self.assertRaises(ValueError):
                hosts.render(line, self.names)

    def test_validate_argv(self):
        self.assertEqual(hosts.validate(",".join(self.names)), self.names)
        for bad in ("", "one.example,one.example", "::1", "one.example\nOther=bad",
                    "one..example", "x.localhost", "a" * 64 + ".example", "127.0.0.1"):
            with self.assertRaises(ValueError):
                hosts.validate(bad)


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for field in ("UNIT", "HOSTS", "HELPER"):
            replacement = patch.object(hosts, field, root / field)
            replacement.start()
            self.addCleanup(replacement.stop)
        hosts.HOSTS.write_bytes(MappingTests.original)
        run = patch("linux.hosts.subprocess.run", side_effect=self.service)
        self.run_mock = run.start()
        self.addCleanup(run.stop)

    @staticmethod
    def service(cmd, **kwargs):
        if cmd[1] == "restart":
            line = next(s for s in hosts.UNIT.read_text().splitlines() if s.startswith("ExecStart="))
            hosts.main(["apply", line.split()[-1]])

    def test_boot_and_remove_twice(self):
        hosts.install(MappingTests.names)
        hosts.install(MappingTests.names)
        managed = hosts.HOSTS.read_bytes()
        self.assertEqual(managed.count(hosts.TAG), 2)
        hosts.HOSTS.write_bytes(MappingTests.original)
        self.service(["systemctl", "restart"])
        self.assertEqual(hosts.HOSTS.read_bytes(), managed)
        hosts.remove()
        hosts.remove()
        self.assertFalse(hosts.HELPER.exists())
        self.assertFalse(hosts.UNIT.exists())
        self.assertEqual(hosts.HOSTS.read_bytes(), MappingTests.original)

    def test_refuse_unrelated_files(self):
        hosts.UNIT.write_text("someone else")
        for operation in (lambda: hosts.install(MappingTests.names), hosts.remove):
            with self.assertRaises(ValueError):
                operation()
        self.run_mock.assert_not_called()
        self.assertEqual(hosts.UNIT.read_text(), "someone else")

    def test_rollback_after_start_failure(self):
        def fail(cmd, **kwargs):
            if cmd[1] == "restart":
                raise subprocess.CalledProcessError(1, cmd)
        self.run_mock.side_effect = fail
        with self.assertRaises(subprocess.CalledProcessError):
            hosts.install(MappingTests.names)
        self.assertFalse(hosts.HELPER.exists())
        self.assertFalse(hosts.UNIT.exists())
        self.assertEqual(hosts.HOSTS.read_bytes(), MappingTests.original)


if __name__ == "__main__":
    unittest.main()
