import importlib.machinery
import importlib.util
import subprocess
import unittest
from unittest.mock import MagicMock, patch

loader = importlib.machinery.SourceFileLoader('colab_agent', 'colab-agent')
spec = importlib.util.spec_from_loader(loader.name, loader)
agent = importlib.util.module_from_spec(spec)
loader.exec_module(agent)


class ServiceTests(unittest.TestCase):
    def test_start_is_background_systemd_request(self):
        with patch.object(agent, 'run') as run, patch.object(agent.subprocess, 'run', return_value=subprocess.CompletedProcess([], 3)):
            agent.start()
        run.assert_called_once_with(['systemctl', '--user', 'start', '--no-block', 'gcolab-agent.service'])

    def test_start_recovers_dead_session(self):
        sessions = subprocess.CompletedProcess([], 0, stdout='[colab] No active sessions found on server.\n')
        with patch.object(agent.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)), \
             patch.object(agent, 'lifecycle_state', return_value=None), patch.object(agent, 'healthy', return_value=False), \
             patch.object(agent, 'run', side_effect=[sessions, None, None]) as run, patch.object(agent, 'STATE'):
            agent.start()
        self.assertEqual(run.call_args_list[1].args[0], ['systemctl', '--user', 'stop', 'gcolab-agent.service'])
        self.assertEqual(run.call_args_list[2].args[0], ['systemctl', '--user', 'start', '--no-block', 'gcolab-agent.service'])

    def test_start_preserves_an_existing_remote_session(self):
        sessions = subprocess.CompletedProcess([], 0, stdout='[gcolab-agent] GPU\n')
        with patch.object(agent.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)), \
             patch.object(agent, 'lifecycle_state', return_value=None), patch.object(agent, 'healthy', return_value=False), \
             patch.object(agent, 'run', return_value=sessions) as run:
            with self.assertRaisesRegex(RuntimeError, 'endpoint is unavailable'):
                agent.start()
        self.assertEqual(run.call_count, 1)

    def test_no_auto_creation_if_named_session_already_exists(self):
        result = subprocess.CompletedProcess([], 0, stdout='[gcolab-agent] GPU\n')
        with patch.object(agent, 'run', return_value=result) as run:
            with self.assertRaisesRegex(RuntimeError, 'already exists'):
                agent.provision()
        self.assertEqual(run.call_count, 1)

    def test_stop_ends_service_and_remote_session(self):
        response = subprocess.CompletedProcess([], 0, stdout='[gcolab-agent] GPU\n')
        with patch.object(agent, 'run', side_effect=[None, response, None]) as run, \
             patch.object(agent.subprocess, 'run'), patch.object(agent, 'STATE') as state:
            agent.stop()
        self.assertEqual(run.call_args_list[0].args[0], ['systemctl', '--user', 'stop', 'gcolab-agent.service'])
        self.assertEqual(run.call_args_list[2].args[0], ['colab', 'stop', '-s', 'gcolab-agent'])


if __name__ == '__main__':
    unittest.main()
