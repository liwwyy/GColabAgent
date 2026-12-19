#!/usr/bin/env python3
"""Desktop tray status for the Colab Ollama bridge."""
import subprocess
import threading

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('AyatanaAppIndicator3', '0.1')
from gi.repository import AyatanaAppIndicator3 as AppIndicator, GLib, Gtk

from status_monitor import StatusTracker, probe

INTERVAL_SECONDS = 15
STATES = {
    'checking': ('Checking', 'network-idle'),
    'starting': ('Starting', 'network-transmit-receive'),
    'stopping': ('Stopping', 'network-transmit-receive'),
    'online': ('Online', 'network-idle'),
    'offline': ('Unavailable', 'network-error'),
    'stopped': ('Stopped', 'network-offline'),
}


class Tray:
    def __init__(self):
        self.tracker = StatusTracker()
        self.checking = False
        self.indicator = AppIndicator.Indicator.new('gcolab-agent', 'network-idle', AppIndicator.IndicatorCategory.APPLICATION_STATUS)
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        menu = Gtk.Menu()
        self.label = Gtk.MenuItem(label='Status: Checking')
        self.label.set_sensitive(False)
        menu.append(self.label)
        menu.append(Gtk.SeparatorMenuItem())
        refresh = Gtk.MenuItem(label='Refresh status')
        refresh.connect('activate', lambda *_: self.check())
        menu.append(refresh)
        quit_item = Gtk.MenuItem(label='Quit status monitor')
        quit_item.connect('activate', lambda *_: Gtk.main_quit())
        menu.append(quit_item)
        menu.show_all()
        self.indicator.set_menu(menu)
        self.show('checking')
        self.check()
        GLib.timeout_add_seconds(INTERVAL_SECONDS, self.check)

    def show(self, state):
        label, icon = STATES[state]
        self.label.set_label('Status: ' + label)
        self.indicator.set_title('Colab Agent: ' + label)
        self.indicator.set_icon_full(icon, 'Colab Agent: ' + label)

    def check(self):
        if not self.checking:
            self.checking = True
            threading.Thread(target=self.check_in_background, daemon=True).start()
        return True

    def check_in_background(self):
        observed = probe()
        GLib.idle_add(self.on_result, observed)

    def on_result(self, observed):
        self.checking = False
        state, notification = self.tracker.update(observed)
        if state:
            self.show(state)
        if notification:
            try:
                subprocess.Popen(['notify-send', '--app-name=Colab Agent', *notification], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                pass
        return False


if __name__ == '__main__':
    Tray()
    Gtk.main()
