# Контракт REST API системи IT Helpdesk

> **Належність документа:** Лабораторна робота №1 (`ЛР1`, `lab01-spec`) | **Проєкт:** IT Helpdesk | **Єдине джерело бізнес-правил:** [`docs/requirements.md`](./requirements.md)

Цей документ визначає маршрути, формати запитів і відповідей, коди статусів та приклади обміну даними для REST API **IT Helpdesk**. Усі обмеження типів, межі довжини полів, матриця переходів статусів 4x4, предикат `Important`, правила часткового оновлення `PATCH` та фіксований порядок перевірки помилок наслідуються з єдиного джерела істини в `docs/requirements.md` (розділ 6).

## 1. Загальні угоди протоколу

* **Формат обміну даними:** `application/json; charset=utf-8`. Часові мітки повертаються у форматі UTC ISO 8601 (`"YYYY-MM-DDTHH:MM:SSZ"`).
* **Ідентифікація користувача:** маршрути `GET /health` та `GET /users` є відкритими. Усі маршрути `/tickets*` зчитують сирий заголовок `X-User-Id`:
  * відсутній, порожній/пробільний заголовок або ціле число `> 0`, відсутнє в таблиці `users`, повертає `401 Unauthorized`;
  * нецілочисельний або `<= 0` рядок (наприклад, `"abc"`, `"0"`, `"-5"`) повертає `422 Unprocessable Content`.
* **Валідація query-параметрів:** моделі параметрів запиту використовують `extra="forbid"`, тому будь-який невідомий query-параметр (наприклад, `GET /tickets?sort=desc`) повертає `422 Unprocessable Content`.
* **Єдина структура тіла помилки та каталог кодів (`401`, `403`, `404`, `409`, `422`):** перехоплення доменних помилок і `RequestValidationError` гарантує єдиний JSON-конверт:
  ```json
  {
    "error": {
      "code": "INVALID_STATUS_TRANSITION",
      "message": "Transition from 'Resolved' to 'In Progress' is forbidden by lifecycle rules."
    }
  }
  ```
  Канонічні значення `error.code`: `UNAUTHORIZED` (`401`), `FORBIDDEN` (`403`), `NOT_FOUND` (`404`), `TICKET_CLOSED` (`409`), `INVALID_STATUS_TRANSITION` (`409`), `VALIDATION_ERROR` (`422`).
* **Порядок пріоритету помилок:** `401 Unauthorized` -> `422 Unprocessable Content` (схема/формат) -> `404 Not Found` -> `403 Forbidden` -> `409 Conflict` -> `422 Unprocessable Content` (семантика існування та ролі `assignee_id`), згідно з `docs/requirements.md`, розділ 6.4.
* **Технічне правило маршрутизації:** статичний шлях `GET /tickets/important` реєструється в роутері раніше за параметризований `GET /tickets/{id}`, щоб сегмент `"important"` не розбирався як цілочисельний `{id}`.

## 2. Перелік маршрутів API (Release MVP)

| № | Метод і шлях | Призначення | Хто має доступ | Успіх | Коди помилок |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `GET /health` | Перевірка працездатності сервісу | Усі (без `X-User-Id`) | `200` | `422` |
| 2 | `GET /users` | Отримання довідника тестових користувачів | Усі (без `X-User-Id`) | `200` | `422` |
| 3 | `POST /tickets` | Створення нової заявки (`FR-01`) | `Employee`, `IT Specialist` | `201` | `401`, `422` |
| 4 | `GET /tickets` | Список заявок з фільтрами `AND` та ізоляцією (`FR-02`) | `Employee` (свої), `IT Specialist` (усі) | `200` | `401`, `422` |
| 5 | `GET /tickets/important` | Список важливих активних заявок (`FR-02`, `US-08`) | `Employee` (свої), `IT Specialist` (усі) | `200` | `401`, `422` |
| 6 | `GET /tickets/{id}` | Деталі однієї заявки (`FR-02`) | `Employee` (своя), `IT Specialist` (будь-яка) | `200` | `401`, `403`, `404`, `422` |
| 7 | `PATCH /tickets/{id}` | Часткове оновлення `category`, `priority`, `assignee_id` (`FR-03`, `FR-05`) | Лише `IT Specialist` | `200` | `401`, `403`, `404`, `409`, `422` |
| 8 | `PATCH /tickets/{id}/status` | Окрема операція зміни статусу заявки (`FR-04`) | Лише призначений `IT Specialist` (`assignee`) | `200` | `401`, `403`, `404`, `409`, `422` |
| 9 | `POST /tickets/{id}/comments` | Додавання коментаря до заявки (`FR-06`) | `Employee` (своя), `IT Specialist` (будь-яка) | `201` | `401`, `403`, `404`, `422` |
| 10 | `GET /tickets/{id}/comments` | Перегляд коментарів заявки (`FR-06`) | `Employee` (своя), `IT Specialist` (будь-яка) | `200` | `401`, `403`, `404`, `422` |

*Зарезервована точка розширення для ЛР4 (поза реалізацією ЛР1-ЛР3):* `POST /tickets/{id}/triage-suggestion` для виклику ізольованого порту `TriageAdvisorPort` (`FR-08`, див. `docs/architecture.md`).

## 3. Детальний опис маршрутів та приклади

### 3.1. `GET /health`

* **Вхідні параметри:** відсутні (`422`, якщо передано невідомі query-параметри).
* **Успішна відповідь (`200 OK`):**
  ```json
  {
    "status": "ok"
  }
  ```

### 3.2. `GET /users`

* **Query-параметри (опційні, `extra="forbid"`):** `role` (`"Employee"` або `"IT Specialist"`).
* **Успішна відповідь (`200 OK`):** масив користувачів, впорядкований за `id ASC`.
* **Помилки:** `422 Unprocessable Content`, якщо передано невідоме значення `role` або зайвий query-параметр.
* **Приклад відповіді (`GET /users?role=IT%20Specialist` -> `200 OK`):**
  ```json
  [
    {
      "id": 3,
      "name": "Ihor Melnyk",
      "role": "IT Specialist"
    },
    {
      "id": 4,
      "name": "Anna Savchenko",
      "role": "IT Specialist"
    }
  ]
  ```

### 3.3. `POST /tickets`

* **Заголовки:** `X-User-Id` (обов'язковий).
* **Тіло запиту (`extra="forbid"`):**
  * `subject` (`string`, обов'язкове, 3..120 символів після `trim`).
  * `description` (`string`, обов'язкове, 1..2000 символів після `trim`).
  * `category` (`string`, обов'язкове: `"Hardware"`, `"Software"` або `"Access"`).
  * Системні поля (`id`, `status`, `priority`, `author_id`, `assignee_id`, `created_at`) не приймаються від клієнта.
* **Успішна відповідь (`201 Created`):** повний об'єкт створеної заявки (`status = "Open"`, `priority = "Not Set"`, `assignee_id = null`).
* **Помилки:**
  * `401 Unauthorized`: відсутній, порожній/пробільний або невідомий `X-User-Id`.
  * `422 Unprocessable Content`: нецілий або `<= 0` формат `X-User-Id`, порожні або позамежові `subject`/`description`, невідома `category` або передача зайвих полів.
* **Приклад успішного запиту (`POST /tickets`, `X-User-Id: 1`):**
  ```json
  {
    "subject": "Primary laser printer offline in Accounting office",
    "description": "Printer on floor 2 does not respond to network print jobs.",
    "category": "Hardware"
  }
  ```
* **Приклад успішної відповіді (`201 Created`):**
  ```json
  {
    "id": 1,
    "subject": "Primary laser printer offline in Accounting office",
    "description": "Printer on floor 2 does not respond to network print jobs.",
    "category": "Hardware",
    "status": "Open",
    "priority": "Not Set",
    "author_id": 1,
    "assignee_id": null,
    "created_at": "2026-10-03T09:10:00Z"
  }
  ```
* **Приклад помилкового запиту створення (`POST /tickets`, `X-User-Id: 1`):**
  ```json
  {
    "subject": "  ",
    "description": "Cannot connect to corporate Wi-Fi",
    "category": "Hardware"
  }
  ```
* **Приклад відповіді з помилкою валідації (`422 Unprocessable Content`):**
  ```json
  {
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "Field 'subject' must contain between 3 and 120 characters after trimming."
    }
  }
  ```

### 3.4. `GET /tickets`

* **Заголовки:** `X-User-Id` (обов'язковий).
* **Query-параметри (усі опційні, `extra="forbid"`, при передачі кількох комбінуються через логічне `AND`):**
  * `status`: `"Open"` | `"In Progress"` | `"Resolved"` | `"Closed"`.
  * `priority`: `"Not Set"` | `"Low"` | `"Medium"` | `"High"` | `"Critical"`.
  * `category`: `"Hardware"` | `"Software"` | `"Access"`.
* **Успішна відповідь (`200 OK`):** масив об'єктів заявок у порядку `created_at ASC, id ASC` (або `[]`, якщо збігів немає). Для ролі `Employee` автоматично застосовується фільтр ізоляції `author_id == X-User-Id` (`BR-13`).
* **Помилки:** `401` (відсутній/порожній/невідомий `X-User-Id`), `422` (нецілий або `<= 0` формат `X-User-Id`, невідомий query-параметр або значення фільтра поза переліком).
* **Приклад відповіді (`GET /tickets?status=Open&priority=Not%20Set&category=Hardware`, `X-User-Id: 3` -> `200 OK`):**
  ```json
  [
    {
      "id": 1,
      "subject": "Primary laser printer offline in Accounting office",
      "description": "Printer on floor 2 does not respond to network print jobs.",
      "category": "Hardware",
      "status": "Open",
      "priority": "Not Set",
      "author_id": 1,
      "assignee_id": null,
      "created_at": "2026-10-03T09:10:00Z"
    }
  ]
  ```

### 3.5. `GET /tickets/important`

* **Заголовки:** `X-User-Id` (обов'язковий). **Query-параметри:** не приймаються (`extra="forbid"`).
* **Логіка відбору:** повертає заявки, для яких виконується предикат `priority IN ('High', 'Critical') AND status != 'Closed'` з урахуванням ізоляції ролі `BR-13` (див. `docs/requirements.md`, `BR-09`, `BR-09.1`). Заявки зі статусом `"Resolved"` і пріоритетом `"High"` або `"Critical"` включаються до відповіді.
* **Успішна відповідь (`200 OK`):** масив важливих заявок за `created_at ASC, id ASC` (або `[]`).
* **Помилки:** `401` (відсутній/порожній/невідомий `X-User-Id`), `422` (нецілий або `<= 0` формат `X-User-Id`, зайві query-параметри).
* **Приклад відповіді (`GET /tickets/important`, `X-User-Id: 3` -> `200 OK`):**
  ```json
  [
    {
      "id": 1,
      "subject": "Primary laser printer offline in Accounting office",
      "description": "Printer on floor 2 does not respond to network print jobs.",
      "category": "Hardware",
      "status": "Resolved",
      "priority": "High",
      "author_id": 1,
      "assignee_id": 3,
      "created_at": "2026-10-03T09:10:00Z"
    }
  ]
  ```

### 3.6. `GET /tickets/{id}`

* **Заголовки:** `X-User-Id` (обов'язковий). **Path-параметри:** `id` (`integer > 0`).
* **Успішна відповідь (`200 OK`):** повний об'єкт заявки.
* **Помилки:** `401` (відсутній/порожній/невідомий `X-User-Id`), `422` (некоректний тип `id` або `X-User-Id`), `404` (заявки не існує), `403` (`Employee` запитує чужу заявку за прямим URL, `BR-13`).
* **Приклад відповіді (`GET /tickets/1`, `X-User-Id: 1` -> `200 OK`):** повертає JSON-об'єкт заявки аналогічно відповіді у п. 3.3.

### 3.7. `PATCH /tickets/{id}`

* **Заголовки:** `X-User-Id` (обов'язковий, роль `IT Specialist`). **Path-параметри:** `id` (`integer > 0`).
* **Тіло запиту (часткове оновлення, `extra="forbid"`, щонайменше одне поле обов'язкове):**
  * `category` (`string`, опційне): `"Hardware"` | `"Software"` | `"Access"`.
  * `priority` (`string`, опційне): `"Low"` | `"Medium"` | `"High"` | `"Critical"` (`null` та `"Not Set"` заборонені).
  * `assignee_id` (`strict integer > 0 | null`, опційне): ID користувача з роллю `"IT Specialist"` (`3` або `4`) або `null` для зняття виконавця.
  * Повна семантика відсутніх полів, `null`, `{}` та атомарності визначена у `docs/requirements.md`, розділ 6.3.
* **Успішна відповідь (`200 OK`):** оновлений об'єкт заявки.
* **Помилки за порядком перевірки:**
  1. `401`: відсутній, порожній/пробільний або невідомий `X-User-Id`.
  2. `422` (схема/формат): невалідний формат `id`/`X-User-Id`, порожнє тіло `{}`, передача незмінних чи невідомих полів (`subject`, `description`, `status`, `author_id`), `priority: null` або `"Not Set"`, `category: null`, або нецілий/`<= 0` формат `assignee_id`.
  3. `404`: заявки `{id}` не існує.
  4. `403`: запит виконано від імені `Employee`.
  5. `409`: заявка перебуває у статусі `"Closed"` (`error.code = "TICKET_CLOSED"`).
  6. `422` (семантика домену): переданий додатний `assignee_id` не знайдено у таблиці `users` або цей користувач має роль `"Employee"`.
* **Приклад запиту (`PATCH /tickets/1`, `X-User-Id: 3`):**
  ```json
  {
    "priority": "High",
    "assignee_id": 3
  }
  ```
* **Приклад успішної відповіді (`200 OK`):**
  ```json
  {
    "id": 1,
    "subject": "Primary laser printer offline in Accounting office",
    "description": "Printer on floor 2 does not respond to network print jobs.",
    "category": "Hardware",
    "status": "Open",
    "priority": "High",
    "author_id": 1,
    "assignee_id": 3,
    "created_at": "2026-10-03T09:10:00Z"
  }
  ```

### 3.8. `PATCH /tickets/{id}/status`

* **Заголовки:** `X-User-Id` (обов'язковий, призначений `IT Specialist`, де `ticket.assignee_id == X-User-Id`). **Path-параметри:** `id` (`integer > 0`).
* **Тіло запиту (`extra="forbid"`):**
  * `status` (`string`, обов'язкове): `"Open"` | `"In Progress"` | `"Resolved"` | `"Closed"`.
  * Дозволені та заборонені переходи визначаються матрицею 4x4 у `docs/requirements.md`, розділ 6.2.
* **Успішна відповідь (`200 OK`):** оновлений об'єкт заявки (включно з ідемпотентним повтором поточного статусу).
* **Помилки за порядком перевірки:**
  1. `401`: відсутній, порожній/пробільний або невідомий `X-User-Id`.
  2. `422`: невалідний формат `id`/`X-User-Id`, відсутнє поле `status`, `null`, невідоме значення статусу або зайві поля.
  3. `404`: заявки `{id}` не існує.
  4. `403`: актор має роль `Employee` або є `IT Specialist`, який не призначений виконавцем цієї заявки (зокрема коли `assignee_id == null`).
  5. `409`: перехід заборонений матрицею 4x4 (`error.code = "INVALID_STATUS_TRANSITION"`).
* **Приклад успішного запиту (`PATCH /tickets/1/status`, `X-User-Id: 3`):**
  ```json
  {
    "status": "In Progress"
  }
  ```
* **Приклад успішної відповіді (`200 OK`):**
  ```json
  {
    "id": 1,
    "subject": "Primary laser printer offline in Accounting office",
    "description": "Printer on floor 2 does not respond to network print jobs.",
    "category": "Hardware",
    "status": "In Progress",
    "priority": "High",
    "author_id": 1,
    "assignee_id": 3,
    "created_at": "2026-10-03T09:10:00Z"
  }
  ```
* **Приклад помилкового запиту переходу зі стану `"Resolved"` (`PATCH /tickets/1/status`, `X-User-Id: 3`):**
  ```json
  {
    "status": "In Progress"
  }
  ```
* **Приклад відповіді з конфліктом переходу (`409 Conflict`):**
  ```json
  {
    "error": {
      "code": "INVALID_STATUS_TRANSITION",
      "message": "Transition from 'Resolved' to 'In Progress' is forbidden by lifecycle rules."
    }
  }
  ```

### 3.9. `POST /tickets/{id}/comments`

* **Заголовки:** `X-User-Id` (обов'язковий). **Path-параметри:** `id` (`integer > 0`).
* **Тіло запиту (`extra="forbid"`):**
  * `text` (`string`, обов'язкове, 1..1000 символів після `trim`).
* **Успішна відповідь (`201 Created`):** створений об'єкт коментаря (дозволено у будь-якому статусі заявки, включно з `"Closed"`).
* **Помилки:**
  * `401`: відсутній, порожній/пробільний або невідомий `X-User-Id`.
  * `422`: невалідний формат `id`/`X-User-Id`, порожній або пробільний `text`, довжина понад 1000 символів або зайві поля.
  * `404`: заявки `{id}` не існує.
  * `403`: `Employee` намагається додати коментар до чужої заявки (`ticket.author_id != X-User-Id`).
* **Приклад успішного запиту (`POST /tickets/1/comments`, `X-User-Id: 3`):**
  ```json
  {
    "text": "Замінено мережевий кабель у кімнаті 204, перевірте друк тестової сторінки."
  }
  ```
* **Приклад успішної відповіді (`201 Created`):**
  ```json
  {
    "id": 1,
    "ticket_id": 1,
    "author_id": 3,
    "text": "Замінено мережевий кабель у кімнаті 204, перевірте друк тестової сторінки.",
    "created_at": "2026-10-03T09:25:00Z"
  }
  ```
* **Приклад помилкового запиту коментування чужої заявки (`POST /tickets/1/comments`, `X-User-Id: 2`):**
  ```json
  {
    "text": "У мене така сама проблема з принтером."
  }
  ```
* **Приклад відповіді з помилкою доступу (`403 Forbidden`):**
  ```json
  {
    "error": {
      "code": "FORBIDDEN",
      "message": "Employee can view and comment only on own tickets."
    }
  }
  ```

### 3.10. `GET /tickets/{id}/comments`

* **Заголовки:** `X-User-Id` (обов'язковий). **Path-параметри:** `id` (`integer > 0`).
* **Успішна відповідь (`200 OK`):** масив коментарів заявки у порядку `created_at ASC, id ASC` (або `[]`, якщо коментарів ще немає).
* **Помилки:** `401` (відсутній/порожній/невідомий `X-User-Id`), `422` (невалідний формат `id`/`X-User-Id`), `404` (заявки `{id}` не існує), `403` (`Employee` запитує коментарі чужої заявки).
* **Приклад відповіді (`GET /tickets/1/comments`, `X-User-Id: 1` -> `200 OK`):**
  ```json
  [
    {
      "id": 1,
      "ticket_id": 1,
      "author_id": 3,
      "text": "Замінено мережевий кабель у кімнаті 204, перевірте друк тестової сторінки.",
      "created_at": "2026-10-03T09:25:00Z"
    }
  ]
  ```
