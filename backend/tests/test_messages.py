import pytest

from app.models.enums import UserRole
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def test_employee_can_search_directory_by_name_or_email(client, make_user_employee, login):
    await make_user_employee("alice@t.dev", UserRole.EMPLOYEE, employee_code="A1", full_name="Alice Khan")
    await make_user_employee("bob@t.dev", UserRole.EMPLOYEE, employee_code="B1", full_name="Bob Malik")
    token = await login("alice@t.dev")

    by_name = await client.get("/api/messages/directory?q=Malik", headers=auth_header(token))
    by_email = await client.get("/api/messages/directory?q=bob@t.dev", headers=auth_header(token))

    assert by_name.status_code == 200
    assert [e["full_name"] for e in by_name.json()] == ["Bob Malik"]
    assert [e["full_name"] for e in by_email.json()] == ["Bob Malik"]


async def test_directory_search_excludes_self(client, make_user_employee, login):
    await make_user_employee("alice2@t.dev", UserRole.EMPLOYEE, employee_code="A2", full_name="Alice Two")
    token = await login("alice2@t.dev")

    res = await client.get("/api/messages/directory?q=Alice", headers=auth_header(token))

    assert res.status_code == 200
    assert res.json() == []


async def test_send_and_receive_message(client, make_user_employee, login):
    await make_user_employee("sender@t.dev", UserRole.EMPLOYEE, employee_code="S1", full_name="Sender One")
    recipient_user, _ = await make_user_employee(
        "recipient@t.dev", UserRole.EMPLOYEE, employee_code="R1", full_name="Recipient One"
    )
    sender_token = await login("sender@t.dev")

    send_res = await client.post(
        "/api/messages",
        headers=auth_header(sender_token),
        json={"recipient_id": str(recipient_user.id), "body": "Hey, got a minute?"},
    )
    assert send_res.status_code == 201, send_res.text

    recipient_token = await login("recipient@t.dev")
    thread_res = await client.get(
        f"/api/messages/with/{send_res.json()['sender_id']}", headers=auth_header(recipient_token)
    )
    assert thread_res.status_code == 200
    bodies = [m["body"] for m in thread_res.json()]
    assert bodies == ["Hey, got a minute?"]


async def test_cannot_message_self(client, make_user_employee, login):
    user, _ = await make_user_employee("solo@t.dev", UserRole.EMPLOYEE, employee_code="SO1")
    token = await login("solo@t.dev")

    res = await client.post(
        "/api/messages", headers=auth_header(token), json={"recipient_id": str(user.id), "body": "hi"}
    )

    assert res.status_code == 400


async def test_conversation_list_shows_last_message_and_unread_count(client, make_user_employee, login):
    sender_user, _ = await make_user_employee("c1@t.dev", UserRole.EMPLOYEE, employee_code="C1", full_name="C One")
    recipient_user, _ = await make_user_employee("c2@t.dev", UserRole.EMPLOYEE, employee_code="C2", full_name="C Two")
    sender_token = await login("c1@t.dev")

    await client.post(
        "/api/messages", headers=auth_header(sender_token),
        json={"recipient_id": str(recipient_user.id), "body": "first"},
    )
    await client.post(
        "/api/messages", headers=auth_header(sender_token),
        json={"recipient_id": str(recipient_user.id), "body": "second"},
    )

    recipient_token = await login("c2@t.dev")
    convos = await client.get("/api/messages/conversations", headers=auth_header(recipient_token))

    assert convos.status_code == 200
    assert len(convos.json()) == 1
    convo = convos.json()[0]
    assert convo["full_name"] == "C One"
    assert convo["last_message"] == "second"
    assert convo["unread_count"] == 2

    # Opening the thread marks those messages read.
    await client.get(f"/api/messages/with/{sender_user.id}", headers=auth_header(recipient_token))
    convos_after = await client.get("/api/messages/conversations", headers=auth_header(recipient_token))
    assert convos_after.json()[0]["unread_count"] == 0


async def test_cannot_message_inactive_user(client, make_user_employee, login, db_session):
    await make_user_employee("active@t.dev", UserRole.EMPLOYEE, employee_code="AC1")
    inactive_user, _ = await make_user_employee("inactive@t.dev", UserRole.EMPLOYEE, employee_code="IN1")
    inactive_user.is_active = False
    await db_session.commit()
    token = await login("active@t.dev")

    res = await client.post(
        "/api/messages", headers=auth_header(token),
        json={"recipient_id": str(inactive_user.id), "body": "hello?"},
    )

    assert res.status_code in (400, 404)
