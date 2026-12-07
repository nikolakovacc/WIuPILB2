# Зрізи IT Helpdesk

Усі маршрути `/tickets*` використовують заголовок `X-User-Id` (`docs/api-contract.md`, розділ 1) та єдиний формат помилок `{"error": {"code", "message"}}`.

## A. Створення й читання заявок
- Код (`app/`): `schemas.py`, `services.py`, `routes.py`, `database.py`
- Тести (`tests/`): `conftest.py`, `test_tickets.py`
- Читати: `docs/api-contract.md` — `POST /tickets`, `GET /tickets`, `GET /tickets/important`, `GET /tickets/{id}`
- Критерії: `docs/requirements.md` — `US-01 (AC-01.1..01.3)`, `US-02 (AC-02.2, AC-02.3)`, `US-05 (AC-05.1)`, `US-08 (AC-08.1, AC-08.2)`
- Сценарії: T01, T02, T03, T13 + ізоляція `Employee` (`BR-13`)

## B. Зміни й стани
- Код (`app/`): `schemas.py`, `services.py`, `routes.py`
- Тести (`tests/`): `test_tickets.py`
- Читати: `docs/api-contract.md` — `PATCH /tickets/{id}`, `PATCH /tickets/{id}/status`; `docs/requirements.md` — розд. 6.2 (матриця 4x4), розд. 6.3 (правила `PATCH`)
- Критерії: `docs/requirements.md` — `US-03 (AC-03.1, AC-03.2)`, `US-04 (AC-04.1..04.3)`, `US-07 (AC-07.1..07.3)`
- Сценарії: T07, T08, T09, T10, T14

## C. Коментарі
- Код (`app/`): `schemas.py`, `services.py`, `routes.py`
- Тести (`tests/`): `test_comments.py`
- Читати: `docs/api-contract.md` — `POST /tickets/{id}/comments`, `GET /tickets/{id}/comments`
- Критерії: `docs/requirements.md` — `US-06 (AC-06.1, AC-06.2)`
- Сценарії: T11, T12 + коментування `Closed` та ізоляція `Employee`

## D. Фільтри
- Код (`app/`): `schemas.py`, `services.py`, `routes.py`
- Тести (`tests/`): `test_tickets.py`
- Читати: `docs/api-contract.md` — `GET /tickets`, параметри `status`, `priority`, `category`
- Критерії: `docs/requirements.md` — `US-02 (AC-02.1)`, `US-05 (AC-05.2)`
- Сценарії: T04, T05, T06 + предикати `matches_status`, `matches_priority`, `matches_category`
