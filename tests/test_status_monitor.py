import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import status_monitor as monitor


class TrackerTests(unittest.TestCase):
    def test_outage_is_debounced_and_recovery_notified(self):
        tracker = monitor.StatusTracker()
        self.assertEqual(tracker.update('online'), ('online', None))
        self.assertEqual(tracker.update('offline'), ('online', None))
        state, message = tracker.update('offline')
        self.assertEqual(state, 'offline')
        self.assertEqual(message[0], 'Connection unavailable')
        self.assertEqual(tracker.update('offline'), ('offline', None))
        self.assertEqual(tracker.update('online')[1][0], 'Connection ready')

    def test_intentional_stop_is_not_reported_as_outage(self):
        tracker = monitor.StatusTracker()
        tracker.update('online')
        self.assertEqual(tracker.update('stopping'), ('stopping', None))
        self.assertEqual(tracker.update('stopped')[1][0], 'Instance stopped')

    def test_transient_failure_is_reset_by_recovery(self):
        tracker = monitor.StatusTracker()
        tracker.update('online')
        tracker.update('offline')
        tracker.update('online')
        self.assertEqual(tracker.update('offline'), ('online', None))

    def test_failed_startup_is_reported(self):
        tracker = monitor.StatusTracker()
        tracker.update('starting')
        self.assertEqual(tracker.update('stopped')[1][0], 'Startup did not complete')


class ProbeTests(unittest.TestCase):
    def test_stopped_and_live_operation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(monitor, 'STATE', Path(tmp)):
            self.assertEqual(monitor.probe(), 'stopped')
            with monitor.operation('starting'):
                self.assertEqual(monitor.probe(), 'starting')
            self.assertEqual(monitor.probe(), 'stopped')

    def test_stale_operation_does_not_hide_failure(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(monitor, 'STATE', Path(tmp)):
            (Path(tmp) / 'operation.json').write_text(json.dumps({'pid': os.getpid(), 'state': 'unknown'}))
            self.assertEqual(monitor.probe(), 'stopped')


if __name__ == '__main__':
    unittest.main()
