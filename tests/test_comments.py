"""Acceptance and contract tests for ticket comments."""

from __future__ import annotations

from fastapi.testclient import TestClient

EMP_1 = {"X-User-Id": "1"}
EMP_2 = {"X-User-Id": "2"}
SPEC_3 = {"X-User-Id": "3"}


def _create_ticket(client: TestClient, headers: dict[str, str] = EMP_1) -> dict:
    resp = client.post(
        "/tickets",
        headers=headers,
        json={
            "subject": "Cannot access portal",
            "description": "403 error on login",
            "category": "Access",
        },
    )
    assert resp.status_code == 201
    return resp.json()


def test_comments_created_when_closed_and_listed_chronologically(
    client: TestClient,
) -> None:
    """T11 / T12 / AC-06.1: Comments work in Closed state and list in chronological order."""
    t = _create_ticket(client, EMP_1)
    client.patch(f"/tickets/{t['id']}", headers=SPEC_3, json={"assignee_id": 3})
    for st in ("In Progress", "Resolved", "Closed"):
        client.patch(f"/tickets/{t['id']}/status", headers=SPEC_3, json={"status": st})

    r1 = client.post(
        f"/tickets/{t['id']}/comments",
        headers=EMP_1,
        json={"text": "  Confirmed after reboot  "},
    )
    r2 = client.post(
        f"/tickets/{t['id']}/comments",
        headers=SPEC_3,
        json={"text": "Glad it works!"},
    )
    assert r1.status_code == 201
    assert r1.json()["text"] == "Confirmed after reboot"
    assert r1.json()["author_id"] == 1
    assert r2.status_code == 201

    r_list = client.get(f"/tickets/{t['id']}/comments", headers=EMP_1)
    assert r_list.status_code == 200
    assert [c["text"] for c in r_list.json()] == [
        "Confirmed after reboot",
        "Glad it works!",
    ]


def test_comments_forbid_foreign_employee_with_403(client: TestClient) -> None:
    """T12 / AC-06.2: Foreign Employee gets 403 on POST/GET comments; missing ticket -> 404."""
    t = _create_ticket(client, EMP_2)
    assert (
        client.post(
            f"/tickets/{t['id']}/comments", headers=EMP_1, json={"text": "Hi"}
        ).status_code
        == 403
    )
    assert client.get(f"/tickets/{t['id']}/comments", headers=EMP_1).status_code == 403
    assert (
        client.post(
            "/tickets/9999/comments", headers=EMP_1, json={"text": "Hi"}
        ).status_code
        == 404
    )


def test_comments_reject_blank_and_over_1000_char_text_with_422(
    client: TestClient,
) -> None:
    """T11 / AC-06.2: Blank or >1000 char comment text returns 422."""
    t = _create_ticket(client, EMP_1)
    assert (
        client.post(
            f"/tickets/{t['id']}/comments", headers=EMP_1, json={"text": "   "}
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/tickets/{t['id']}/comments",
            headers=EMP_1,
            json={"text": "a" * 1001},
        ).status_code
        == 422
    )
    assert client.get(f"/tickets/{t['id']}/comments", headers=EMP_1).json() == []

    r_min = client.post(
        f"/tickets/{t['id']}/comments", headers=EMP_1, json={"text": " a "}
    )
    r_max = client.post(
        f"/tickets/{t['id']}/comments", headers=EMP_1, json={"text": "b" * 1000}
    )
    assert r_min.status_code == 201
    assert r_min.json()["text"] == "a"
    assert r_max.status_code == 201
