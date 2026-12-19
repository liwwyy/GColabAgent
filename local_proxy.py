#!/usr/bin/env python3
"""Forward local OpenCode requests to the current authenticated Colab tunnel."""
import http.client
import http.server
import json
import pathlib
import urllib.parse

STATE = pathlib.Path.home() / '.local/state/gcolab-agent/connection.json'

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(self, fmt, *args):
        pass
    def forward(self):
        headers_sent = False
        try:
            data = json.loads(STATE.read_text())
            url = urllib.parse.urlsplit(data['url'])
            if url.scheme != 'https' or not url.hostname.endswith('.trycloudflare.com'):
                raise ValueError('Invalid tunnel URL')
            length = int(self.headers.get('Content-Length', '0'))
            if length < 0 or length > 32 * 1024 * 1024:
                self.send_error(413)
                return
            body = self.rfile.read(length) if length else None
            conn = http.client.HTTPSConnection(url.hostname, timeout=600)
            conn.request(self.command, self.path, body, {'Authorization': 'Bearer ' + data['token'], 'Content-Type': 'application/json'})
            response = conn.getresponse()
            self.send_response(response.status)
            for header in ('Content-Type', 'Content-Length'):
                if response.getheader(header):
                    self.send_header(header, response.getheader(header))
            self.end_headers()
            headers_sent = True
            while True:
                chunk = response.read1(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
            conn.close()
        except (OSError, ValueError, KeyError, http.client.HTTPException):
            if not headers_sent:
                try:
                    self.send_error(502, 'Colab tunnel unavailable; check colab-agent status')
                except OSError:
                    pass
            self.close_connection = True
    do_GET = forward
    do_POST = forward

http.server.ThreadingHTTPServer(('127.0.0.1', 11436), Handler).serve_forever()
