import pytest
from fakes import FakeClient

import triage
from samples import LATE


def test_late_email_becomes_a_ticket():
    client = FakeClient("ticket_late.json")
    ticket = triage.triage(client, LATE)
    assert isinstance(ticket, triage.Ticket)
    assert ticket.category == "late_delivery"
    assert ticket.order_id == "SH-1042"
    sent = client.messages.calls[0]
    assert sent["messages"][0]["content"].startswith("<email>")


def test_bad_category_is_rejected():
    with pytest.raises(ValueError):
        triage.Ticket(category="shipping_delay", urgency="high",
                      order_id=None, summary="x")
