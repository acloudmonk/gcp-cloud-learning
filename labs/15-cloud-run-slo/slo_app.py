import os
from http import HTTPStatus
from http.server import ThreadingHTTPServer

from app import CapstoneHandler


class SloHandler(CapstoneHandler):
    def do_GET(self):
        if self.path == "/lab-error":
            self.send_error(HTTPStatus.SERVICE_UNAVAILABLE, "Synthetic lab failure")
            return

        super().do_GET()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    with ThreadingHTTPServer(("0.0.0.0", port), SloHandler) as server:
        server.serve_forever()
