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

FUNCTIONS = {
    "get_order": get_order,
    "search_books": search_books,
    "check_stock": check_stock,
}


def run_tool(name, tool_input):
    """Run one tool. Returns (text for Claude, is_error)."""
    try:
        result = FUNCTIONS[name](**tool_input)
    except Exception as error:
        return f"{type(error).__name__}: {error}", True
    return json.dumps(result, sort_keys=True), False
