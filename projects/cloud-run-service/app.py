import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class CapstoneHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            status = HTTPStatus.OK
            payload = {"status": "ok"}
        else:
            status = HTTPStatus.NOT_FOUND
            payload = {"error": "not found"}

        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    with ThreadingHTTPServer(("0.0.0.0", port), CapstoneHandler) as server:
        server.serve_forever()
