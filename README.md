# Colab Ollama bridge

Runs OpenCode locally and connects it to Ollama on a Colab T4 GPU through an authenticated Cloudflare Quick Tunnel. T3 Code's OpenCode provider lists the model as **DeepSeek 9B (Colab)**.

Run `./colab-agent install` once to install the user service and add `colab-agent` to `~/.local/bin` (which should be on your PATH). The service is not enabled at login and only starts when requested:

```sh
colab-agent start   # starts in the background
colab-agent status  # shows startup progress and connection status
colab-agent logs    # shows recent service logs
colab-agent stop    # stops the service and the Colab runtime
```

The user service uses the signed-in user's Colab credentials and continues running after the terminal closes while the user session remains active. It does not automatically recreate a runtime after a failure or reboot. `stop` contacts Colab to release the runtime; if that fails, retry it when connectivity is restored.

The desktop tray monitor shows whether the bridge is online, unavailable, starting, stopping, or stopped. It checks the model-list endpoint every 15 seconds and sends desktop notifications when the connection goes down or recovers, or when the instance stops. Two consecutive failed checks are required before an existing connection is reported down. This checks endpoint availability, not whether a model response can be generated.

Install and start the tray monitor with `./colab-agent tray-install`; it starts automatically in future graphical sessions. It requires GTK 3, Python GObject, Ayatana AppIndicator, `notify-send`, and a desktop tray implementing StatusNotifierItem. Remove it with `./colab-agent tray-uninstall`.

Select OpenCode and **DeepSeek 9B (Colab)** when starting a T3 Code thread. OpenCode runs locally and can use local files and commands according to the permissions granted in T3. Prompts, relevant file contents, and tool outputs travel via Cloudflare to Colab.

`start` reuses a healthy connection or creates a T4 runtime, installs Ollama, downloads the model, and preloads it before exposing the endpoint. Fresh starts may take several minutes. Ollama keeps the model in memory while the runtime remains active, avoiding the initial load timeout. `stop` terminates the named runtime and local proxy. The runtime and downloaded model are temporary, so a terminated runtime needs to be rebuilt. If the session exists but its connection is broken, run `stop` followed by `start`.

The local proxy listens on loopback and does not authenticate other processes on this machine; the remote endpoint requires a random bearer token. The temporary token and URL are stored in `~/.local/state/gcolab-agent/connection.json`, readable only by the local user. Colab GPU availability and runtime lifetime are not guaranteed. Cloudflare tunnels do not change Google's Colab usage restrictions; see the [Colab FAQ](https://research.google.com/colaboratory/faq.html). Stop the session when done.
