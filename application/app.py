"""GuardRail sample application: a tiny web server with a health endpoint."""
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

# Settings come from environment variables, with safe defaults.
HOST = os.environ.get("APP_HOST", "127.0.0.1")  # localhost only
PORT = int(os.environ.get("APP_PORT", "8080"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


class Handler(BaseHTTPRequestHandler):
    """Handles incoming HTTP GET requests."""

    def _send_json(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {"status": "ok"})
        elif self.path == "/":
            self._send_json(200, {"message": "GuardRail sample app is running"})
        else:
            self._send_json(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        # Send the web server's access log through our logger
        logging.info("%s - %s", self.address_string(), fmt % args)


def main():
    server = HTTPServer((HOST, PORT), Handler)
    logging.info("Starting app on %s:%s", HOST, PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Stopping app")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()