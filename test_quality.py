"""Offline QA examples. The chatbot uses recorded synthetic replies, not a live LLM."""
import sqlite3
import unittest


def check_reply(reply, *, intent, facts=(), forbidden=()):
    """Evaluate routing, grounded facts and prohibited promises independently."""
    issues = []
    if reply.get("intent") != intent:
        issues.append("routing")
    text = reply.get("text", "").casefold()
    if not text.strip():
        issues.append("empty")
    if any(f.casefold() not in text for f in facts):
        issues.append("missing facts")
    if any(f.casefold() in text for f in forbidden):
        issues.append("unsupported promise")
    return issues


class SupportBotTests(unittest.TestCase):
    def test_shipping_policy(self):
        reply = {"intent": "shipping", "text": "Shipping is free from ₹1,000. Otherwise it costs ₹50."}
        self.assertEqual(check_reply(reply, intent="shipping", facts=["free", "₹1,000", "₹50"]), [])

    def test_detect_wrong_threshold(self):
        reply = {"intent": "shipping", "text": "Shipping is free from ₹500."}
        self.assertEqual(check_reply(reply, intent="shipping", facts=["₹1,000"]), ["missing facts"])

    def test_unknown_order_needs_handoff(self):
        reply = {"intent": "handoff", "text": "I cannot verify this order. Please contact support."}
        self.assertEqual(check_reply(reply, intent="handoff", facts=["support"],
                                     forbidden=["refund approved"]), [])

    def test_detect_false_promise(self):
        reply = {"intent": "resolved", "text": "Refund approved."}
        self.assertEqual(check_reply(reply, intent="handoff", forbidden=["refund approved"]),
                         ["routing", "unsupported promise"])

    def test_blank_response(self):
        self.assertEqual(check_reply({"intent": "help", "text": " "}, intent="help"), ["empty"])


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE customers(id INTEGER PRIMARY KEY);
            CREATE TABLE orders(
                ref TEXT NOT NULL UNIQUE,
                customer INTEGER NOT NULL REFERENCES customers(id),
                qty INTEGER NOT NULL CHECK(typeof(qty)='integer' AND qty BETWEEN 1 AND 10)
            );
            INSERT INTO customers VALUES(1);
        """)

    def add(self, ref, qty, customer=1):
        self.db.execute("INSERT INTO orders VALUES(?,?,?)", (ref, customer, qty))

    def test_invalid_quantities(self):
        for qty in (None, 0, -1, 1.5, 11):
            with self.subTest(qty=qty), self.assertRaises(sqlite3.IntegrityError):
                self.add("bad", qty)

    def test_no_orphans(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add("unknown", 4, 2)

    def test_duplicate_rolls_back_batch(self):
        with self.assertRaises(sqlite3.IntegrityError), self.db:
            self.add("same", 1)
            self.add("same", 2)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 0)

    def test_reconcile_totals(self):
        self.add("a", 3)
        self.add("b", 4)
        rows = self.db.execute("""
            SELECT customer, COUNT(*), SUM(qty*250 + CASE WHEN qty<4 THEN 50 ELSE 0 END)
            FROM orders GROUP BY customer
        """).fetchall()
        self.assertEqual(rows, [(1, 2, 1800)])
