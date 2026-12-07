"""Acceptance and contract tests for tickets, auth, filters, and persistence."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services import matches_category, matches_priority, matches_status

EMP_1 = {"X-User-Id": "1"}
EMP_2 = {"X-User-Id": "2"}
SPEC_3 = {"X-User-Id": "3"}
SPEC_4 = {"X-User-Id": "4"}


def _create_ticket(
    client: TestClient,
    headers: dict[str, str] = EMP_1,
    *,
    subject: str = "Printer offline in room 204",
    description: str = "Network printer does not respond.",
    category: str = "Hardware",
) -> dict:
    resp = client.post(
        "/tickets",
        headers=headers,
        json={"subject": subject, "description": description, "category": category},
    )
    assert resp.status_code == 201
    return resp.json()


def test_health_and_users_endpoints(client: TestClient) -> None:
    """Verify open /health and /users endpoints and query validation."""
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json() == {"status": "ok"}
    assert client.get("/health?extra=1").status_code == 422

    r_users = client.get("/users")
    assert r_users.status_code == 200
    assert [u["id"] for u in r_users.json()] == [1, 2, 3, 4]

    r_specs = client.get("/users", params={"role": "IT Specialist"})
    assert r_specs.status_code == 200
    assert [u["id"] for u in r_specs.json()] == [3, 4]
    assert client.get("/users?role=Admin").status_code == 422
    assert client.get("/users?unknown=1").status_code == 422


def test_missing_or_unknown_x_user_id_returns_401_and_invalid_format_422(
    client: TestClient,
) -> None:
    """NFR-02/NFR-04: X-User-Id missing/blank/unknown -> 401; non-int/<=0 -> 422."""
    assert client.get("/tickets").status_code == 401
    assert client.get("/tickets", headers={"X-User-Id": "   "}).status_code == 401
    assert client.get("/tickets", headers={"X-User-Id": "999"}).status_code == 401

    for bad in ("abc", "0", "-5", "1.5"):
        resp = client.get("/tickets", headers={"X-User-Id": bad})
        assert resp.status_code == 422
        assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_create_ticket_returns_201_with_server_defaults(client: TestClient) -> None:
    """T01 / AC-01.1: Create ticket sets id, Open, Not Set, author_id, assignee_id=None."""
    resp = client.post(
        "/tickets",
        headers=EMP_1,
        json={
            "subject": "Printer offline in room 204",
            "description": "Cannot print documents",
            "category": "Hardware",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["id"] >= 1
    assert data["author_id"] == 1
    assert data["status"] == "Open"
    assert data["priority"] == "Not Set"
    assert data["assignee_id"] is None
    assert data["created_at"].endswith("Z")


@pytest.mark.parametrize(
    ("subject", "expected_status"),
    [
        ("  ab  ", 422),
        ("  VPN  ", 201),
        ("x" * 120, 201),
        ("x" * 121, 422),
    ],
)
def test_create_ticket_trims_subject_at_three_char_boundary(
    client: TestClient, subject: str, expected_status: int
) -> None:
    """T02 / AC-01.2: Subject length boundaries 2/3/120/121 after trim."""
    resp = client.post(
        "/tickets",
        headers=EMP_1,
        json={"subject": subject, "description": "Valid desc", "category": "Access"},
    )
    assert resp.status_code == expected_status
    if expected_status == 201:
        assert resp.json()["subject"] == subject.strip()


def test_create_ticket_rejects_invalid_length_or_category_with_422(
    client: TestClient,
) -> None:
    """AC-01.3: Blank description, unknown category, or extra fields return 422."""
    r1 = client.post(
        "/tickets",
        headers=EMP_1,
        json={"subject": "Valid", "description": "   ", "category": "Hardware"},
    )
    r2 = client.post(
        "/tickets",
        headers=EMP_1,
        json={"subject": "Valid", "description": "Desc", "category": "Network"},
    )
    r3 = client.post(
        "/tickets",
        headers=EMP_1,
        json={
            "subject": "Valid",
            "description": "Desc",
            "category": "Hardware",
            "status": "Closed",
        },
    )
    assert r1.status_code == 422
    assert r2.status_code == 422
    assert r3.status_code == 422
    assert client.get("/tickets", headers=SPEC_3).json() == []


def test_employee_list_and_detail_isolate_foreign_tickets_with_403_and_missing_with_404(
    client: TestClient,
) -> None:
    """T03 / AC-02.2 / AC-02.3: Employee sees only own tickets; foreign -> 403; missing -> 404."""
    t1 = _create_ticket(client, EMP_1, subject="Emp1 ticket")
    t2 = _create_ticket(client, EMP_2, subject="Emp2 ticket")

    r_list = client.get("/tickets", headers=EMP_1)
    assert r_list.status_code == 200
    assert [t["id"] for t in r_list.json()] == [t1["id"]]

    assert client.get(f"/tickets/{t1['id']}", headers=EMP_1).status_code == 200
    assert client.get(f"/tickets/{t2['id']}", headers=EMP_1).status_code == 403
    assert client.get("/tickets/9999", headers=EMP_1).status_code == 404
    assert client.get("/tickets/0", headers=EMP_1).status_code == 422


def test_list_tickets_combines_three_filters_with_and_in_created_order(
    client: TestClient,
) -> None:
    """T04 / T06 / AC-02.1: Filters status, priority, category combine with AND."""
    t1 = _create_ticket(client, EMP_1, subject="Ticket one", category="Software")
    t2 = _create_ticket(client, EMP_1, subject="Ticket two", category="Software")
    t3 = _create_ticket(client, EMP_2, subject="Ticket three", category="Hardware")
    t4 = _create_ticket(client, EMP_2, subject="Ticket four", category="Access")

    client.patch(
        f"/tickets/{t2['id']}",
        headers=SPEC_3,
        json={"priority": "High", "assignee_id": 3},
    )
    client.patch(
        f"/tickets/{t2['id']}/status",
        headers=SPEC_3,
        json={"status": "In Progress"},
    )
    client.patch(f"/tickets/{t3['id']}", headers=SPEC_3, json={"priority": "High"})

    r_status = client.get("/tickets", headers=SPEC_3, params={"status": "Closed"})
    assert r_status.status_code == 200
    assert r_status.json() == []

    r_and = client.get(
        "/tickets",
        headers=SPEC_3,
        params={"status": "In Progress", "priority": "High", "category": "Software"},
    )
    assert r_and.status_code == 200
    assert [t["id"] for t in r_and.json()] == [t2["id"]]

    r_all = client.get("/tickets", headers=SPEC_3)
    assert [t["id"] for t in r_all.json()] == [t1["id"], t2["id"], t3["id"], t4["id"]]

    r_only_status = client.get("/tickets", headers=SPEC_3, params={"status": "In Progress"})
    assert [t["id"] for t in r_only_status.json()] == [t2["id"]]

    r_only_priority = client.get("/tickets", headers=SPEC_3, params={"priority": "High"})
    assert [t["id"] for t in r_only_priority.json()] == [t2["id"], t3["id"]]


def test_list_and_detail_reflect_updated_status_and_assignee(
    client: TestClient,
) -> None:
    """AC-05.1: GET /tickets and GET /tickets/{id} agree on status and assignee_id."""
    t = _create_ticket(client, EMP_1, subject="Track progress")
    client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 3})
    client.patch(
        f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": "In Progress"}
    )

    for headers in (EMP_1, SPEC_3):
        items = client.get("/tickets", headers=headers).json()
        detail = client.get(f"/tickets/{t['id']}", headers=headers).json()
        assert len(items) == 1
        assert items[0]["status"] == detail["status"] == "In Progress"
        assert items[0]["assignee_id"] == detail["assignee_id"] == 3


def test_list_tickets_rejects_invalid_enum_or_unknown_query_param_with_422(
    client: TestClient,
) -> None:
    """T05 / AC-05.2: Unknown filter value or unsupported query param -> 422."""
    assert client.get("/tickets?priority=Urgent", headers=SPEC_3).status_code == 422
    assert client.get("/tickets?status=Pending", headers=SPEC_3).status_code == 422
    assert client.get("/tickets?sort=desc", headers=SPEC_3).status_code == 422


def test_important_tickets_include_high_critical_resolved_exclude_closed_and_isolate_employee(
    client: TestClient,
) -> None:
    """AC-08.1 / AC-08.2: Important includes High/Critical non-Closed (incl. Resolved)."""
    t1 = _create_ticket(client, EMP_1, subject="Critical active")
    t2 = _create_ticket(client, EMP_2, subject="High resolved")
    t3 = _create_ticket(client, EMP_1, subject="Critical closed")
    _create_ticket(client, EMP_1, subject="Normal open")

    client.patch(
        f"/tickets/{t1['id']}",
        headers=SPEC_3,
        json={"priority": "Critical", "assignee_id": 3},
    )
    client.patch(
        f"/tickets/{t1['id']}/status", headers=SPEC_3, json={"status": "In Progress"}
    )

    client.patch(
        f"/tickets/{t2['id']}",
        headers=SPEC_3,
        json={"priority": "High", "assignee_id": 3},
    )
    for st in ("In Progress", "Resolved"):
        client.patch(f"/tickets/{t2['id']}/status", headers=SPEC_3, json={"status": st})

    client.patch(
        f"/tickets/{t3['id']}",
        headers=SPEC_3,
        json={"priority": "Critical", "assignee_id": 3},
    )
    for st in ("In Progress", "Resolved", "Closed"):
        client.patch(f"/tickets/{t3['id']}/status", headers=SPEC_3, json={"status": st})

    r_spec = client.get("/tickets/important", headers=SPEC_3)
    assert r_spec.status_code == 200
    assert [t["id"] for t in r_spec.json()] == [t1["id"], t2["id"]]

    r_emp1 = client.get("/tickets/important", headers=EMP_1)
    assert r_emp1.status_code == 200
    assert [t["id"] for t in r_emp1.json()] == [t1["id"]]

    client.patch(f"/tickets/{t2['id']}/status", headers=SPEC_3, json={"status": "Closed"})
    r_empty = client.get("/tickets/important", headers=EMP_2)
    assert r_empty.status_code == 200
    assert r_empty.json() == []


def test_description_length_boundaries(client: TestClient) -> None:
    """CLR-01: description boundaries 1 and 2000 pass (201); 2001 fails (422)."""
    r_min = client.post(
        "/tickets",
        headers=EMP_1,
        json={"subject": "Valid", "description": "  a  ", "category": "Access"},
    )
    assert r_min.status_code == 201
    assert r_min.json()["description"] == "a"

    r_max = client.post(
        "/tickets",
        headers=EMP_1,
        json={"subject": "Valid", "description": "d" * 2000, "category": "Access"},
    )
    assert r_max.status_code == 201

    r_over = client.post(
        "/tickets",
        headers=EMP_1,
        json={"subject": "Valid", "description": "d" * 2001, "category": "Access"},
    )
    assert r_over.status_code == 422


def test_patch_ticket_updates_priority_and_category_preserving_omitted_fields(
    client: TestClient,
) -> None:
    """T07 / AC-04.1: Partial PATCH updates priority/category, preserves omitted fields."""
    t = _create_ticket(client, EMP_1, subject="VPN issue", category="Software")
    resp = client.patch(
        f"/tickets/{t['id']}",
        headers=SPEC_3,
        json={"priority": "High", "category": "Access"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["priority"] == "High"
    assert data["category"] == "Access"
    assert data["subject"] == "VPN issue"
    assert data["assignee_id"] is None


def test_patch_ticket_rejects_empty_body_not_set_priority_and_immutable_fields_with_422(
    client: TestClient,
) -> None:
    """T07 / T14 / AC-04.2 / AC-04.3: Empty {}, null, Not Set, immutable/unknown -> 422."""
    t = _create_ticket(client, EMP_1)
    bad_bodies = [
        {},
        {"priority": None},
        {"priority": "Not Set"},
        {"category": None},
        {"subject": "Changed"},
        {"status": "In Progress"},
        {"unknown": 123},
    ]
    for body in bad_bodies:
        resp = client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json=body)
        assert resp.status_code == 422


def test_patch_ticket_returns_409_when_closed_and_403_for_employee(
    client: TestClient,
) -> None:
    """AC-04.3 / AC-03.2: Employee PATCH -> 403; Closed ticket PATCH -> 409."""
    t = _create_ticket(client, EMP_1)
    assert (
        client.patch(
            f"/tickets/{t['id']}", headers=EMP_1, json={"priority": "Low"}
        ).status_code
        == 403
    )

    client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 3})
    for st in ("In Progress", "Resolved", "Closed"):
        client.patch(f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": st})

    r_closed = client.patch(
        f"/tickets/{t['id']}", headers=SPEC_3, json={"priority": "Low"}
    )
    assert r_closed.status_code == 409
    assert r_closed.json()["error"]["code"] == "TICKET_CLOSED"


def test_combined_error_priority_and_nfr04_envelope(client: TestClient) -> None:
    """CLR-04 / Section 6.4 / NFR-04: Error priority 401 -> 422 -> 404 -> 403 -> 409 -> 422."""
    t = _create_ticket(client, EMP_1)
    client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 3})
    for st in ("In Progress", "Resolved", "Closed"):
        client.patch(f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": st})

    # 401 beats 422 on invalid path/body without X-User-Id
    assert client.get("/tickets/abc").status_code == 401
    assert client.patch(f"/tickets/{t['id']}", json={}).status_code == 401

    # Format 422 beats 409 on Closed ticket; StrictInt rejects bool
    assert (
        client.patch(
            f"/tickets/{t['id']}", headers=SPEC_3, json={"priority": None}
        ).status_code
        == 422
    )
    assert (
        client.patch(
            f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": True}
        ).status_code
        == 422
    )
    # Role 403 beats 409 on Closed ticket
    assert (
        client.patch(
            f"/tickets/{t['id']}", headers=EMP_1, json={"priority": "Low"}
        ).status_code
        == 403
    )
    # State 409 beats semantic 422 (assignee_id=1 Employee) on Closed ticket
    assert (
        client.patch(
            f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 1}
        ).status_code
        == 409
    )

    # NFR-04: unified JSON error envelope without SQL/traceback/path leakage
    samples = [
        client.get("/tickets"),
        client.get(f"/tickets/{t['id']}", headers=EMP_2),
        client.get("/tickets/9999", headers=SPEC_3),
        client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json={"priority": "Low"}),
        client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json={}),
    ]
    for resp in samples:
        body = resp.json()
        assert set(body.keys()) == {"error"}
        assert set(body["error"].keys()) == {"code", "message"}
        msg = body["error"]["message"].lower()
        assert "select " not in msg
        assert "traceback" not in msg
        assert "c:\\" not in msg


def test_assign_and_unassign_it_specialist_with_explicit_null(
    client: TestClient,
) -> None:
    """T08 / AC-03.1: Assign IT Specialist and unassign with explicit null."""
    t = _create_ticket(client, EMP_1)
    r_assign = client.patch(
        f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 4}
    )
    assert r_assign.status_code == 200
    assert r_assign.json()["assignee_id"] == 4

    r_unassign = client.patch(
        f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": None}
    )
    assert r_unassign.status_code == 200
    assert r_unassign.json()["assignee_id"] is None


def test_assign_rejects_employee_and_nonexistent_user_with_422(
    client: TestClient,
) -> None:
    """T08 / AC-03.2: Assigning Employee or nonexistent user -> 422."""
    t = _create_ticket(client, EMP_1)
    assert (
        client.patch(
            f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 1}
        ).status_code
        == 422
    )
    assert (
        client.patch(
            f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 999}
        ).status_code
        == 422
    )


def test_mixed_patch_rolls_back_atomically_on_invalid_assignee(
    client: TestClient,
) -> None:
    """AC-04.2 / FR-07: Mixed valid priority + invalid assignee_id changes nothing."""
    t = _create_ticket(client, EMP_1)
    client.patch(
        f"/tickets/{t['id']}",
        headers=SPEC_3,
        json={"priority": "High", "assignee_id": 3},
    )
    r_bad = client.patch(
        f"/tickets/{t['id']}",
        headers=SPEC_3,
        json={"priority": "Critical", "assignee_id": 999},
    )
    assert r_bad.status_code == 422

    after = client.get(f"/tickets/{t['id']}", headers=SPEC_3).json()
    assert after["priority"] == "High"
    assert after["assignee_id"] == 3


def test_status_lifecycle_advances_linearly_and_repeats_idempotently(
    client: TestClient,
) -> None:
    """T09 / AC-07.1: Open -> In Progress -> Resolved -> Closed + idempotent repeat."""
    t = _create_ticket(client, EMP_1)
    client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 3})

    for st in ("In Progress", "In Progress", "Resolved", "Resolved", "Closed", "Closed"):
        resp = client.patch(
            f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": st}
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == st


def test_status_matrix_4x4_rejects_skips_rollbacks_and_reopen_with_409(
    client: TestClient,
) -> None:
    """T10 / AC-07.2: Invalid transitions (skips, rollbacks, Closed->Open) return 409."""
    t = _create_ticket(client, EMP_1)
    client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 3})

    for bad in ("Resolved", "Closed"):
        r = client.patch(
            f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": bad}
        )
        assert r.status_code == 409
        assert r.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"

    client.patch(
        f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": "In Progress"}
    )
    for bad in ("Open", "Closed"):
        assert (
            client.patch(
                f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": bad}
            ).status_code
            == 409
        )

    client.patch(
        f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": "Resolved"}
    )
    for bad in ("Open", "In Progress"):
        assert (
            client.patch(
                f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": bad}
            ).status_code
            == 409
        )

    client.patch(
        f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": "Closed"}
    )
    for bad in ("Open", "In Progress", "Resolved"):
        assert (
            client.patch(
                f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": bad}
            ).status_code
            == 409
        )
    assert client.get(f"/tickets/{t['id']}", headers=SPEC_3).json()["status"] == "Closed"


def test_status_change_forbids_unassigned_other_specialist_and_employee_with_403(
    client: TestClient,
) -> None:
    """AC-07.3: Only assigned IT Specialist can change status; others get 403."""
    t = _create_ticket(client, EMP_1)
    assert (
        client.patch(
            f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": "In Progress"}
        ).status_code
        == 403
    )

    client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 3})
    assert (
        client.patch(
            f"/tickets/{t['id']}/status", headers=SPEC_4, json={"status": "In Progress"}
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/tickets/{t['id']}/status", headers=EMP_1, json={"status": "In Progress"}
        ).status_code
        == 403
    )


def test_tickets_and_comments_persist_in_sqlite_across_app_restart(
    db_path: Path,
) -> None:
    """T13 / NFR-03: Recreating app on same SQLite file preserves data and seed users."""
    app1 = create_app(db_path)
    c1 = TestClient(app1)
    t = _create_ticket(c1, EMP_1, subject="Persistent ticket")
    c1.post(
        f"/tickets/{t['id']}/comments",
        headers=EMP_1,
        json={"text": "First comment"},
    )

    app2 = create_app(db_path)
    c2 = TestClient(app2)
    assert len(c2.get("/users").json()) == 4
    r_ticket = c2.get(f"/tickets/{t['id']}", headers=EMP_1)
    assert r_ticket.status_code == 200
    assert r_ticket.json()["subject"] == "Persistent ticket"
    r_comments = c2.get(f"/tickets/{t['id']}/comments", headers=EMP_1)
    assert r_comments.status_code == 200
    assert [c["text"] for c in r_comments.json()] == ["First comment"]


def test_pure_filter_predicates() -> None:
    """Step 6 microexperiment unit tests for matches_status, matches_priority, matches_category."""
    sample = {"status": "Open", "priority": "High", "category": "Hardware"}
    assert matches_status(sample, None) is True
    assert matches_status(sample, "Open") is True
    assert matches_status(sample, "Closed") is False

    assert matches_priority(sample, None) is True
    assert matches_priority(sample, "High") is True
    assert matches_priority(sample, "Low") is False

    assert matches_category(sample, None) is True
    assert matches_category(sample, "Hardware") is True
    assert matches_category(sample, "Access") is False
