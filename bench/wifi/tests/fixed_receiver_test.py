from pathlib import Path
import sys
import io
import json
from contextlib import redirect_stdout
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fixed_receiver as bench


class Port:
    def __init__(self):
        self.commands = []
    def write(self, command):
        self.commands.append(command)


class Trials(unittest.TestCase):
    def run_trial(self, events):
        ports = {role: Port() for role in (6, 9, 'witness')}
        idle = [(6,'WIFI_BENCH,live=0'), (9,'WIFI_BENCH,live=0'), ('witness','WITNESS,channel=0')]
        roles = [(c,f'PULSE,role={c},version=1,ready=1,offered=0') for c in (6,9)]
        batches = [idle, roles, [('witness','WITNESS,ready=1,channel=6,heard=0')], events, idle]
        with patch.object(bench,'read_reports',side_effect=batches):
            try:
                output = io.StringIO()
                with redirect_stdout(output):
                    bench.trial(ports,6)
                return json.loads(output.getvalue())
            finally:
                self.assertTrue(all(port.commands[-1] == b'0' for port in ports.values()))

    def test_partial_start(self):
        with self.assertRaises(RuntimeError):
            self.run_trial([(6,'WIFI_BENCH,started=1,channel=6'),(9,'WIFI_BENCH,start_failed=1')])

    def test_imperfect_score(self):
        report = self.run_trial([(c,f'WIFI_BENCH,started=1,channel={c}') for c in (6,9)] +
                       [(6,'PULSE,offered=7'),(6,'PULSE,offered=7')] +
                       [(c,'WIFI_BENCH,live=0,elapsed_ms=120000,failed=9') for c in (6,9)] +
                       [('witness','WITNESS,channel=6,heard=5')])
        self.assertEqual(report["scheduled"], 20)
        self.assertEqual(report["driver_accepted"], 3)
        self.assertEqual(report["independently_heard"], 2)
        self.assertEqual(report["background_rejections"], 9)
        self.assertIsNone(bench.windows(None))


if __name__ == '__main__':
    unittest.main()
