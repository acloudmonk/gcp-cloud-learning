import hashlib
import json
import os
from http import HTTPStatus
from http.server import ThreadingHTTPServer

from google.api_core.exceptions import GoogleAPIError
from google.cloud import firestore

from event_handler import EventHandler


@firestore.transactional
def record_once(transaction, receipt, counter):
    if receipt.get(transaction=transaction).exists:
        return False

    transaction.set(receipt, {"processed_at": firestore.SERVER_TIMESTAMP})
    transaction.set(counter, {"count": firestore.Increment(1)}, merge=True)
    return True


class IdempotentHandler(EventHandler):
    def process_event(self, message_id):
        source = self.headers.get("ce-source")
        if not source:
            return HTTPStatus.BAD_REQUEST

        event_key = json.dumps([source, message_id]).encode("utf-8")
        receipt_id = hashlib.sha256(event_key).hexdigest()
        receipt = self.database.collection("receipts").document(receipt_id)
        counter = self.database.collection("counters").document("events")
        try:
            applied = record_once(self.database.transaction(), receipt, counter)
        except (GoogleAPIError, ValueError):
            print(json.dumps({"event": "receipt_transaction_failed"}), flush=True)
            return HTTPStatus.SERVICE_UNAVAILABLE

        print(json.dumps({"event": "receipt_checked", "applied": applied}), flush=True)
        return HTTPStatus.NO_CONTENT

    def do_GET(self):
        if self.path != "/count":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        try:
            counter = self.database.collection("counters").document("events").get()
        except GoogleAPIError:
            self.send_error(HTTPStatus.SERVICE_UNAVAILABLE)
            return

        count = (counter.to_dict() or {}).get("count", 0)
        body = json.dumps({"count": count}).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    IdempotentHandler.database = firestore.Client(
        project=os.environ["FIRESTORE_PROJECT"], database=os.environ["FIRESTORE_DATABASE"]
    )
    port = int(os.environ.get("PORT", "8080"))
    with ThreadingHTTPServer(("0.0.0.0", port), IdempotentHandler) as server:
        server.serve_forever()
