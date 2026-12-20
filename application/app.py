"""GuardRail sample application: a tiny web server with a health endpoint."""
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

# Settings come from environment variables, with safe defaults.
HOST = os.environ.get("APP_HOST", "127.0.0.1")  # localhost only
PORT = int(os.environ.get("APP_PORT", "8080"))

# Test-only memory leak, OFF unless APP_ENABLE_LEAK=1 is set.
ENABLE_LEAK = os.environ.get("APP_ENABLE_LEAK") == "1"
_leaked = []  # keeps the test memory alive until the app restarts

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

    def _leak(self):
        """Test only: hold some megabytes of memory (max 200 per request)."""
        query = parse_qs(urlparse(self.path).query)
        try:
            mb = int(query.get("mb", ["10"])[0])
        except ValueError:
            mb = 0
        mb = max(0, min(mb, 200))
        _leaked.append(b"x" * (mb * 1024 * 1024))
        total = sum(len(chunk) for chunk in _leaked) // (1024 * 1024)
        logging.warning("TEST LEAK: added %s MB, total %s MB", mb, total)
        self._send_json(200, {"leaked_mb_total": total})

    def _hang(self):
        """Test only: block this single-threaded server for N seconds (max 900)."""
        import time
        query = parse_qs(urlparse(self.path).query)
        try:
            seconds = int(query.get("seconds", ["60"])[0])
        except ValueError:
            seconds = 60
        seconds = max(0, min(seconds, 900))
        logging.warning("TEST HANG: blocking for %d seconds", seconds)
        time.sleep(seconds)
        self._send_json(200, {"hung_seconds": seconds})

    def do_GET(self):
        route = self.path.split("?")[0]
        if route == "/health":
            self._send_json(200, {"status": "ok"})
        elif route == "/":
            self._send_json(200, {"message": "GuardRail sample app is running"})
        elif route == "/hang" and ENABLE_LEAK:
            self._hang()
        elif route == "/leak" and ENABLE_LEAK:
            self._leak()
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
