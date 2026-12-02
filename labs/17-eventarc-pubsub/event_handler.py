import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


PUBSUB_EVENT = "google.cloud.pubsub.topic.v1.messagePublished"


class EventHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        message_id = self.headers.get("ce-id")
        if self.headers.get("ce-type") != PUBSUB_EVENT or not message_id:
            self.send_error(HTTPStatus.BAD_REQUEST, "Expected a Pub/Sub CloudEvent")
            return

        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size < 1:
                raise ValueError("Missing request body")
            envelope = json.loads(self.rfile.read(size))
        except ValueError:
            self.send_error(HTTPStatus.BAD_REQUEST, "Invalid event body")
            return

        if not isinstance(envelope, dict) or not isinstance(envelope.get("message"), dict):
            self.send_error(HTTPStatus.BAD_REQUEST, "Missing Pub/Sub message")
            return

        self.send_response(self.process_event(message_id))
        self.end_headers()

    def process_event(self, message_id):
        print(json.dumps({"event": "pubsub_received", "message_id": message_id}), flush=True)
        return HTTPStatus.NO_CONTENT


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    with ThreadingHTTPServer(("0.0.0.0", port), EventHandler) as server:
        server.serve_forever()
