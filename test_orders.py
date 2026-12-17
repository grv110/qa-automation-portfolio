"""In-memory order API for local contract tests. Bind to loopback only."""
import json
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import BaseHTTPRequestHandler, HTTPServer


class Orders(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/orders":
            return self.reply(404, {"error": "not_found"})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "expected_json"})
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        except ValueError:
            return self.reply(400, {"error": "invalid_json"})
        qty = data.get("quantity") if isinstance(data, dict) else None
        if type(qty) is not int or not 1 <= qty <= 10:
            return self.reply(422, {"error": "invalid_quantity"})
        key = len(self.server.orders) + 1
        price = qty * 250
        record = {"id": key, "quantity": qty, "total": price + (50 if price < 1000 else 0)}
        self.server.orders[f"/orders/{key}"] = record
        self.reply(201, record)

    def do_GET(self):
        if self.path not in self.server.orders:
            return self.reply(404, {"error": "not_found"})
        self.reply(200, self.server.orders[self.path])


def create_server():
    server = HTTPServer(("127.0.0.1", 0), Orders)
    server.orders = {}
    return server


class OrderContract(unittest.TestCase):
    def setUp(self):
        server = create_server()
        worker = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)
        self.base = f"http://127.0.0.1:{server.server_port}"

    def request(self, status, path="/orders", data=None, mime="application/json"):
        if data is not None and not isinstance(data, bytes):
            data = json.dumps(data).encode()
        req = Request(self.base + path, data=data, headers={"Content-Type": mime})
        try:
            result = urlopen(req, timeout=3)
        except HTTPError as error:
            result = error
        with result:
            self.assertEqual(result.status, status)
            self.assertEqual(result.headers.get_content_type(), "application/json")
            return json.load(result)

    def test_create_then_read(self):
        order = self.request(201, data={"quantity": 3})
        self.assertEqual(order, {"id": 1, "quantity": 3, "total": 800})
        self.assertEqual(self.request(200, "/orders/1"), order)

    def test_shipping_and_distinct_ids(self):
        for key, (qty, price) in enumerate([(1, 300), (4, 1000), (10, 2500)], 1):
            order = self.request(201, data={"quantity": qty})
            self.assertEqual(order, {"id": key, "quantity": qty, "total": price})

    def test_reject_invalid_quantities_without_creating_orders(self):
        for value in [None, True, "2", 0, -1, 11, 1.25]:
            with self.subTest(value=value):
                result = self.request(422, data={"quantity": value})
                self.assertEqual(result, {"error": "invalid_quantity"})
        self.assertEqual(self.request(404, "/orders/1"), {"error": "not_found"})

    def test_missing_quantity(self):
        self.assertEqual(self.request(422, data={}), {"error": "invalid_quantity"})

    def test_malformed_json(self):
        self.assertEqual(self.request(400, data=b"{"), {"error": "invalid_json"})

    def test_media_type(self):
        response = self.request(415, data=b"3", mime="text/plain")
        self.assertEqual(response, {"error": "expected_json"})

    def test_missing_order(self):
        self.assertEqual(self.request(404, "/orders/77"), {"error": "not_found"})
