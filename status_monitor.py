"""Read bridge state without contacting the Colab control plane."""
import json
import os
import pathlib
import urllib.request
from contextlib import contextmanager

STATE = pathlib.Path.home() / '.local/state/gcolab-agent'
MODEL = 'eriktonon/deepseek-v4.1-flash-1017:9b'


def lifecycle_state():
    try:
        data = json.loads((STATE / 'operation.json').read_text())
        if data['state'] not in ('starting', 'stopping'):
            return None
        os.kill(int(data['pid']), 0)
        return data['state']
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None


@contextmanager
def operation(state):
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = STATE / 'operation.json'
    temp = STATE / ('operation.%d.tmp' % os.getpid())
    try:
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as out:
            json.dump({'state': state, 'pid': os.getpid()}, out)
        os.replace(temp, path)
        yield
    finally:
        temp.unlink(missing_ok=True)
        try:
            if json.loads(path.read_text()).get('pid') == os.getpid():
                path.unlink(missing_ok=True)
        except (OSError, ValueError):
            pass


def probe():
    state = lifecycle_state()
    if state:
        return state
    if not (STATE / 'connection.json').exists():
        return 'stopped'
    try:
        with urllib.request.urlopen('http://127.0.0.1:11436/v1/models', timeout=8) as response:
            data = json.load(response)
        return 'online' if any(x.get('id') == MODEL for x in data.get('data', [])) else 'offline'
    except (OSError, ValueError, AttributeError, TypeError):
        return 'offline'


class StatusTracker:
    """Require two consecutive failures before declaring a previously live bridge down."""
    def __init__(self):
        self.state = None
        self.failures = 0

    def update(self, observed):
        previous = self.state
        if observed == 'offline' and previous in ('online', 'starting'):
            self.failures += 1
            if self.failures < 2:
                return previous, None
        else:
            self.failures = 0
        self.state = observed
        if previous == observed:
            return observed, None
        if observed == 'offline':
            return observed, ('Connection unavailable', 'The Colab model endpoint cannot be reached. Check the runtime or tunnel.')
        if observed == 'online' and previous in ('offline', 'starting'):
            return observed, ('Connection ready', 'The Colab model endpoint is available.')
        if observed == 'stopped' and previous in ('online', 'stopping'):
            return observed, ('Instance stopped', 'The Colab bridge was stopped.')
        if observed == 'stopped' and previous == 'starting':
            return observed, ('Startup did not complete', 'The Colab bridge did not become available.')
        return observed, None
