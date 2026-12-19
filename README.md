# Colab Ollama bridge

Runs OpenCode locally and connects it to Ollama on a Colab T4 GPU through an authenticated Cloudflare Quick Tunnel. T3 Code's OpenCode provider lists the model as **DeepSeek 9B (Colab)**.

```sh
./colab-agent status
./colab-agent start
./colab-agent stop
```

Select OpenCode and **DeepSeek 9B (Colab)** when starting a T3 Code thread. OpenCode runs locally and can use local files and commands according to the permissions granted in T3. Prompts, relevant file contents, and tool outputs travel via Cloudflare to Colab.

`start` reuses a healthy connection or creates a T4 runtime, installs Ollama, downloads the model, and preloads it before exposing the endpoint. Fresh starts may take several minutes. Ollama keeps the model in memory while the runtime remains active, avoiding the initial load timeout. `stop` terminates the named runtime and local proxy. The runtime and downloaded model are temporary, so a terminated runtime needs to be rebuilt. If the session exists but its connection is broken, run `stop` followed by `start`.

The local proxy listens on loopback and does not authenticate other processes on this machine; the remote endpoint requires a random bearer token. The temporary token and URL are stored in `~/.local/state/gcolab-agent/connection.json`, readable only by the local user. Colab GPU availability and runtime lifetime are not guaranteed. Cloudflare tunnels do not change Google's Colab usage restrictions; see the [Colab FAQ](https://research.google.com/colaboratory/faq.html). Stop the session when done.
