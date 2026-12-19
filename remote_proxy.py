#!/usr/bin/env python3
"""Bearer-protected, inference-only proxy for an Ollama loopback server."""
import hmac
import http.client
import http.server
import os

TOKEN = os.environ['GCOLAB_TOKEN']
ALLOWED = {'/v1/models', '/v1/chat/completions', '/api/tags', '/api/chat'}

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(self, fmt, *args):
        pass
    def handle_request(self):
        if not hmac.compare_digest(self.headers.get('Authorization', ''), 'Bearer ' + TOKEN):
            self.send_error(401)
            return
        if self.path.split('?', 1)[0] not in ALLOWED:
            self.send_error(404)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length < 0 or length > 32 * 1024 * 1024:
                self.send_error(413)
                return
            body = self.rfile.read(length) if length else None
            upstream = http.client.HTTPConnection('127.0.0.1', 11434, timeout=600)
            upstream.request(self.command, self.path, body=body, headers={'Content-Type': 'application/json'})
            response = upstream.getresponse()
            self.send_response(response.status)
            for header in ('Content-Type', 'Content-Length'):
                if response.getheader(header):
                    self.send_header(header, response.getheader(header))
            self.end_headers()
            while True:
                chunk = response.read1(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
            upstream.close()
        except (OSError, http.client.HTTPException, ValueError):
            self.close_connection = True
    do_GET = handle_request
    do_POST = handle_request

http.server.ThreadingHTTPServer(('127.0.0.1', 11435), Handler).serve_forever()
