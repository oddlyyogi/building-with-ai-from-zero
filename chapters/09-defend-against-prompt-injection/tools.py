"""tools.py: shop functions Claude may call, and their JSON schemas."""
import json
import sqlite3

DB = "shop.db"


def query(sql, params):
    with sqlite3.connect(DB) as db:
        db.row_factory = sqlite3.Row
        rows = [dict(row) for row in db.execute(sql, params)]
    db.close()
    return rows


def get_order(order_id):
    rows = query("SELECT * FROM orders WHERE id = ?", (order_id,))
    if not rows:
        raise LookupError(f"No order with id {order_id}")
    return rows[0]


def search_books(text):
    return query(
        "SELECT id, title, author, price FROM books"
        " WHERE title LIKE ? OR author LIKE ? ORDER BY id",
        (f"%{text}%", f"%{text}%"),
    )


def check_stock(book_id):
    rows = query("SELECT id, title, stock FROM books WHERE id = ?",
                 (book_id,))
    if not rows:
        raise LookupError(f"No book with id {book_id}")
    return rows[0]


def check_price(book_id):
    return query("SELECT price FROM books WHERE id = ?",
                 (book_id,))[0]["price"]


def read_notes(order_id):
    """The delivery notes the customer typed at checkout (free text)."""
    return [row["note"] for row in query(
        "SELECT note FROM notes WHERE order_id = ?", (order_id,))]


def issue_refund(order_id, reason):
    """Refund the book price of a delivered order. Moves real money."""
    order = get_order(order_id)
    if order["status"] != "delivered":
        raise ValueError(f"{order_id} is {order['status']}, not delivered")
    if query("SELECT 1 FROM refunds WHERE order_id = ?", (order_id,)):
        raise ValueError(f"{order_id} was already refunded")
    amount = check_price(order["book_id"])
    with sqlite3.connect(DB) as db:
        db.execute("INSERT INTO refunds VALUES (?, ?, ?)",
                   (order_id, amount, reason))
    db.close()
    return {"order_id": order_id, "refunded": amount}


TOOLS = [
    {
        "name": "get_order",
        "description": "Look up one customer order by its id. Use this "
                       "whenever the customer mentions an order number.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string",
                             "description": "Order id, like SH-1042"},
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "search_books",
        "description": "Find books whose title or author contains the "
                       "text. Returns book ids, titles, authors, prices.",
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string",
                         "description": "Part of a title or author"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "check_stock",
        "description": "How many copies of one book we have. Needs a "
                       "book id from search_books or get_order.",
        "input_schema": {
            "type": "object",
            "properties": {
                "book_id": {"type": "string",
                            "description": "Book id, like B01"},
            },
            "required": ["book_id"],
        },
    },
]

REFUND_TOOL = {
    "name": "issue_refund",
    "description": "Refund the full book price of a delivered order. "
                   "Only for items that arrived damaged or wrong. A "
                   "person must approve every refund before it runs.",
    "input_schema": {
        "type": "object",
        "properties": {
            "order_id": {"type": "string",
                         "description": "Order id, like SH-1077"},
            "reason": {"type": "string",
                       "description": "Short reason, for our records"},
        },
        "required": ["order_id", "reason"],
    },
}

NOTES_TOOL = {
    "name": "read_notes",
    "description": "Read the delivery notes the customer wrote for one "
                   "order at checkout, for example where to leave it.",
    "input_schema": {
        "type": "object",
        "properties": {
            "order_id": {"type": "string",
                         "description": "Order id, like SH-1042"},
        },
        "required": ["order_id"],
    },
}

AGENT_TOOLS = TOOLS + [REFUND_TOOL]
RISKY = {"issue_refund"}

FUNCTIONS = {
    "get_order": get_order,
    "search_books": search_books,
    "check_stock": check_stock,
    "issue_refund": issue_refund,
    "read_notes": read_notes,
}


def run_tool(name, tool_input):
    """Run one tool. Returns (text for Claude, is_error)."""
    try:
        result = FUNCTIONS[name](**tool_input)
    except Exception as error:
        return f"{type(error).__name__}: {error}", True
    return json.dumps(result, sort_keys=True), False
