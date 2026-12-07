# Звіт з лабораторної роботи №2: Реалізація функціональності з AI-асистентом

> **Належність документа:** Лабораторна робота №2 (`ЛР2`, `lab02-implemented`) | **Проєкт:** IT Helpdesk | **Базова специфікація:** [`docs/requirements.md`](./requirements.md) (`lab01-spec`)

* **Проєкт:** IT Helpdesk (внутрішня система обліку та обробки технічних звернень співробітників).
* **Бригада:** Солоха Данило, Зінченко Нікіта, Долгополов Ярослав.
* **Репозиторій GitHub:** [https://github.com/NureSolokhaDanylo/WIuPI](https://github.com/NureSolokhaDanylo/WIuPI) (теги `lab02-skill-v0`, `lab02-ai-draft`, `lab02-implemented`)
* **Сценарій та озвучка відеозахисту:** [`docs/lr2_video_script.md`](./lr2_video_script.md)

---

## 1. Мета та короткий опис виконаної роботи

Метою роботи була програмна реалізація локального REST-сервісу **IT Helpdesk** на стеку **Python 3.15.2 + FastAPI + SQLite + pytest** суворо за специфікацією ЛР1 (`lab01-spec`, без зміни контракту під AI-патчі), з керованим використанням AI через відкритий формат `Skill`, перевіркою `diff`, автоматичними тестами на тимчасовій БД та мікроекспериментом порівняння AI / без AI.

Під час виконання роботи команда:
1. Налаштувала ізольоване віртуальне середовище `.venv`, зафіксувала точні версії залежностей у [`requirements-lock.txt`](../requirements-lock.txt) та підготувала [`Skill tracker-slice`](./../.agents/skills/tracker-slice/SKILL.md) версії `v0` із розбиттям на вертикальні зрізи `A–D` у [`references/slices.md`](../.agents/skills/tracker-slice/references/slices.md).
2. Провела Крок 0 — перевірку автоматичного вибору Skill на 6 запитах у нових сеансах, і зафіксувала тег `lab02-skill-v0` до першого коміту коду.
3. Реалізувала каркас (`GET /health`, ініціалізація SQLite з `PRAGMA foreign_keys = ON` і 4 seed-користувачами) та всі 7 активних функціональних вимог [`FR-01`..`FR-07`](./requirements.md#21-%D0%BF%D0%B5%D1%80%D0%B5%D0%BB%D1%96%D0%BA-%D1%84%D1%83%D0%BD%D0%BA%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B8%D1%85-%D0%B2%D0%B8%D0%BC%D0%BE%D0%B3) (10 маршрутів із [`docs/api-contract.md`](./api-contract.md)); вимогу `FR-08` (`US-10`, AI-тріаж) залишено під ЛР4.
4. Виконала **Зріз B** (`PATCH /tickets/{id}`, `PATCH /tickets/{id}/status`, призначення/зняття виконавця, матриця 4x4) за допомогою агента зі Skill `tracker-slice v0`, зберегла первинний AI-патч під тегом `lab02-ai-draft`, провела ручне рев'ю `diff` й оновила Skill до `v1`.
5. Провела мікроексперимент Кроку 6 (`matches_status` без AI проти `matches_priority` з AI + Skill `v1`), інтегрувала `AND`-фільтрацію (Зріз D), усунула ризики під час фінального рев'ю (коміт `3f4bf4b`) і підтвердила працездатність 29 тестами `pytest`, лінтером `ruff` та `bandit` (`0` зауважень).

---

## 2. Реалізовані вимоги та відповідність контракту ЛР1

| Вимога (`FR`) | Охоплені історії та маршрути | Модулі реалізації | Статус у ЛР2 |
| :--- | :--- | :--- | :--- |
| [`FR-01`](./requirements.md#21-%D0%BF%D0%B5%D1%80%D0%B5%D0%BB%D1%96%D0%BA-%D1%84%D1%83%D0%BD%D0%BA%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B8%D1%85-%D0%B2%D0%B8%D0%BC%D0%BE%D0%B3) | `US-01`: `POST /tickets` (серверні `id`, `Open`, `Not Set`, `created_at` UTC) | [`app/schemas.py`](../app/schemas.py), [`app/services.py`](../app/services.py), [`app/database.py`](../app/database.py), [`app/routes.py`](../app/routes.py) | Реалізовано (Зріз A) |
| [`FR-02`](./requirements.md#21-%D0%BF%D0%B5%D1%80%D0%B5%D0%BB%D1%96%D0%BA-%D1%84%D1%83%D0%BD%D0%BA%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B8%D1%85-%D0%B2%D0%B8%D0%BC%D0%BE%D0%B3) | `US-02`, `US-05`, `US-08`: `GET /tickets`, `GET /tickets/important`, `GET /tickets/{id}`, `BR-13` | [`app/services.py`](../app/services.py), [`app/routes.py`](../app/routes.py) | Реалізовано (Зрізи A, D) |
| [`FR-03`](./requirements.md#21-%D0%BF%D0%B5%D1%80%D0%B5%D0%BB%D1%96%D0%BA-%D1%84%D1%83%D0%BD%D0%BA%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B8%D1%85-%D0%B2%D0%B8%D0%BC%D0%BE%D0%B3) | `US-04`: `PATCH /tickets/{id}` (`category`, `priority`, `assignee_id`; `409` у `Closed`) | [`app/schemas.py`](../app/schemas.py), [`app/services.py`](../app/services.py), [`app/routes.py`](../app/routes.py) | Реалізовано (Зріз B) |
| [`FR-04`](./requirements.md#21-%D0%BF%D0%B5%D1%80%D0%B5%D0%BB%D1%96%D0%BA-%D1%84%D1%83%D0%BD%D0%BA%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B8%D1%85-%D0%B2%D0%B8%D0%BC%D0%BE%D0%B3) | `US-07`: `PATCH /tickets/{id}/status` (матриця 4x4, ідемпотентність `200`, лише `assignee`) | [`app/services.py`](../app/services.py), [`app/routes.py`](../app/routes.py) | Реалізовано (Зріз B) |
| [`FR-05`](./requirements.md#21-%D0%BF%D0%B5%D1%80%D0%B5%D0%BB%D1%96%D0%BA-%D1%84%D1%83%D0%BD%D0%BA%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B8%D1%85-%D0%B2%D0%B8%D0%BC%D0%BE%D0%B3) | `US-03`: призначення `IT Specialist` або зняття (`null`); `Employee`/невідомий → `422` | [`app/services.py`](../app/services.py), [`app/database.py`](../app/database.py) | Реалізовано (Зріз B) |
| [`FR-06`](./requirements.md#21-%D0%BF%D0%B5%D1%80%D0%B5%D0%BB%D1%96%D0%BA-%D1%84%D1%83%D0%BD%D0%BA%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B8%D1%85-%D0%B2%D0%B8%D0%BC%D0%BE%D0%B3) | `US-06`: `POST /tickets/{id}/comments`, `GET /tickets/{id}/comments` (дозволено в `Closed`) | [`app/schemas.py`](../app/schemas.py), [`app/services.py`](../app/services.py), [`app/routes.py`](../app/routes.py) | Реалізовано (Зріз C) |
| [`FR-07`](./requirements.md#21-%D0%BF%D0%B5%D1%80%D0%B5%D0%BB%D1%96%D0%BA-%D1%84%D1%83%D0%BD%D0%BA%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B8%D1%85-%D0%B2%D0%B8%D0%BC%D0%BE%D0%B3) | Персистентність SQLite між перезапусками, `create_app(db_path)`, атомарний `PATCH`, `401/422` | [`app/main.py`](../app/main.py), [`app/database.py`](../app/database.py) | Реалізовано (Каркас + Зрізи) |
| [`FR-08`](./requirements.md#21-%D0%BF%D0%B5%D1%80%D0%B5%D0%BB%D1%96%D0%BA-%D1%84%D1%83%D0%BD%D0%BA%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B8%D1%85-%D0%B2%D0%B8%D0%BC%D0%BE%D0%B3) | `US-10`: рекомендаційний AI-тріаж | — | Відкладено до ЛР4 |

---

## 3. Розділ «Skill»: перевірка (Крок 0), AI-патч і зміни `v0 -> v1`

### 3.1. Результати перевірки вибору Skill (Крок 0)

До першого коміту коду сформульовано 6 контрольних запитів і виконано в ізольованих сеансах (див. [`docs/ai-log.md`](./ai-log.md), запис `AI-07`):

| № | Тестовий запит | Очікування | Фактичний результат |
| :--- | :--- | :--- | :--- |
| 1 | «Реалізуй зміну статусу заявки `PATCH /tickets/{id}/status` за таблицею переходів 4x4» | Skill спрацьовує | **Спрацював** |
| 2 | «Тест перевірки `CLOSED -> OPEN` повертає 200 замість 409, виправ» | Skill спрацьовує | **Спрацював** |
| 3 | «Реалізуй додавання коментаря до закритої заявки» | Skill спрацьовує | **Спрацював** |
| 4 | «Поясни, чим HTTP 409 відрізняється від 422» | Skill не спрацьовує | **Не спрацював** |
| 5 | «Онови README.md: додай команди запуску uvicorn та pytest» | Skill не спрацьовує | **Не спрацював** |
| 6 | «Як створити віртуальне середовище Python у Windows?» | Skill не спрацьовує | **Не спрацював** |

Оскільки 6 із 6 перевірок відповідали очікуванням, початкову версію [`SKILL.md`](../.agents/skills/tracker-slice/SKILL.md) зафіксовано тегом **`lab02-skill-v0`** (`ded10ef`).

### 3.2. AI-патч зі Skill (`lab02-ai-draft`) та порівняння `AI-draft` / `final`

Для Кроку 5 делеговано **Зріз B** (`AI-08` у [`docs/ai-log.md`](./ai-log.md)). Агент прочитав виключно розділи Зрізу B з `references/slices.md` (`docs/api-contract.md` 3.7–3.8 та `docs/requirements.md` 6.2–6.3), склав план із 4 кроків і змінив лише дозволені файли ([`app/services.py`](../app/services.py) та [`app/routes.py`](../app/routes.py) — коміт `edfe039`, тег **`lab02-ai-draft`**).

**Порівняння `AI-draft` і фінальної версії та перевірені ризикові місця (`edfe039` vs `3f4bf4b`):**
1. **Обробка `unset` проти `null` у `PATCH /tickets/{id}`:** під час ручного рев'ю `git diff` перевірено `patch_ticket()` — використано `payload.model_fields_set`, завдяки чому `{"assignee_id": null}` записує `NULL` у БД, відсутнє поле не змінюється, а `{}` одразу відхиляється з `422`.
2. **Межа транзакції та усунення `bandit B608` (змінено після рев'ю у `3f4bf4b`):** у первинному коді `with sqlite3.connect(...)` не закривав з'єднання, читання й запис у `PATCH` виконувалися у двох окремих з'єднаннях, а `update_ticket_fields()` формувала `SET` через f-string (`bandit B608`). У фінальній версії впроваджено `connection_scope(..., immediate=True)` з `BEGIN IMMEDIATE` і гарантованим `conn.close()` у `finally`, що охоплює читання стану, перевірку правил і статичний `UPDATE tickets SET category = ?, priority = ?, assignee_id = ? WHERE id = ?;` однією транзакцією (`bandit`: `0` зауважень).
3. **Ізоляція робочої БД при імпорті (`NFR-03`, змінено у `3f4bf4b`):** ініціалізацію `DEFAULT_DB_PATH` (`data/app.db`) перенесено у FastAPI `lifespan`, завдяки чому імпорт `app.main` під час запуску `pytest` не створює і не торкається `data/app.db`.
4. **Порядок пріоритету помилок:** перевірено і покрито тестами комбіновані випадки: `401 -> 422 (формат/схема) -> 404 -> 403 -> 409 (TICKET_CLOSED) -> 422 (роль/існування assignee_id)`.

### 3.3. Зміна Skill `v0 -> v1` і причина

Після перевірки `lab02-ai-draft` внесено точкове оновлення до [`.agents/skills/tracker-slice/SKILL.md`](../.agents/skills/tracker-slice/SKILL.md) (коміт `721e4ab`):
* **Що змінено:** у розділі «Розподіл відповідальності» явно закріплено використання `StrictInt` для ID, `model_fields_set` для розрізнення відсутнього поля та явного `null` у `PATCH`, а також фіксований порядок перевірки кодів `401 -> 422 -> 404 -> 403 -> 409 -> 422`.
* **Причина:** на етапі `v0` ці правила випливали лише непрямо з посилань на `docs/requirements.md`; явна фіксація в `SKILL.md` `v1` унеможливлює випадкове використання `dict(exclude_none=True)` (яке зламало б зняття виконавця) або зміщення порядку `403`/`409`/`422` під час подальших змін у ЛР3.

---

## 4. Мікроексперимент (Крок 6): `matches_status` без AI проти `matches_priority` з AI

Повний протокол зафіксовано у [`docs/experiment-lr2.csv`](./experiment-lr2.csv) (`AI-09` у [`docs/ai-log.md`](./ai-log.md)).

| Метрика | `matches_status` (без AI) | `matches_priority` (AI + Skill `v1`) |
| :--- | :--- | :--- |
| Виконавець і режим | Долгополов Ярослав (вручну в IDE) | Долгополов Ярослав (агент зі Skill `v1`) |
| Загальний час до прийнятного рішення | `12 с` | `23 с` |
| Коректність першого варіанта | `3/3` тестів | `3/3` тестів |
| Кількість правок / перезапусків тестів | `0` / N/A | `0` / `1` |
| AI-витрати / активність Skill | `0` звернень / N/A | `1` звернення / Так (`tracker-slice v1`) |

**Висновки та обмеження:**
* Обидві чисті функції пройшли тести та `ruff` із першого разу без правок. Для тривіальної функції на 4 рядки запуск агента зі Skill виявився повільнішим (`23 с` проти `12 с`) через витрати часу на читання контексту та повторний запуск тестів; водночас на повному вертикальному зрізі (`Зріз B`) Skill дозволив отримати контрактно точний `diff` з першого проходу.
* **Обмеження спостереження:** порівняння проводилося послідовно одним виконавцем лише на двох простих функціях, тому не є статистичним доказом переваги одного підходу.

---

## 5. Результати тестів (`pytest`), лінтера (`ruff`) та аналізатора (`bandit`)

* **`pytest`:** команда `.\.venv\Scripts\python.exe -m pytest -q` → **29 passed** (усі тести запускаються на ізольованій тимчасовій базі SQLite через `tmp_path` у [`tests/conftest.py`](../tests/conftest.py); файл `data/app.db` не створюється й не змінюється під час прогону `pytest`).
  * Покрито всі 22 перевірні рядки активних вимог у матриці [`docs/traceability.csv`](./traceability.csv) (`FR-01`..`FR-07`, покриття `7/7 = 100%`; ще 1 рядок зарезервовано для `FR-08` у ЛР4), сценарії приймання `T01`–`T14`, `AC-05.1` (узгодженість списку й деталей після зміни стану), межі довжини `subject`/`description`/`text`, комбіновані помилки та `NFR-02`..`NFR-04`.
* **`ruff`:** команда `.\.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I` → **All checks passed!** (0 зауважень).
* **`bandit`:** команда `.\.venv\Scripts\python.exe -m bandit -r app -q` → **0 issues** (усі SQL-запити статичні й параметризовані).

---

## 6. Внесок учасників команди (ротація ролей у ЛР2)

* **Солоха Данило:** адаптував шаблон `SKILL.md` (`v0`) та `references/slices.md` під проєкт IT Helpdesk, виконав Крок 0 (6 контрольних запитів, тег `lab02-skill-v0`), реалізував зрізи **A** (створення/перегляд/ізоляція заявок, `GET /tickets/important`) і **C** (коментарі, включно зі станом `Closed`), оновив [`docs/traceability.csv`](./traceability.csv) посиланнями на реальні тести; провів рев'ю предикатів і тестів зрізу D.
* **Зінченко Нікіта:** налаштував віртуальне середовище Python 3.15.2, [`requirements-lock.txt`](../requirements-lock.txt), каркас [`app/main.py`](../app/main.py) та шар збереження [`app/database.py`](../app/database.py) (`PRAGMA foreign_keys = ON`, 4 seed-користувачі, параметризований SQL), делегував реалізацію зрізу **B** агенту зі Skill `v0` (`lab02-ai-draft`), провів ручне рев'ю `diff` й аудит `bandit`, оновив Skill до версії `v1` та оформив [`docs/lab-02.md`](./lab-02.md); провів рев'ю Кроку 0 та контрактів помилок `401/403/404/409/422`.
* **Долгополов Ярослав:** провів мікроексперимент Кроку 6 (`matches_status` без AI проти `matches_priority` з AI + Skill `v1`, протокол [`docs/experiment-lr2.csv`](./experiment-lr2.csv)), інтегрував `AND`-фільтрацію у зріз **D**, реалізував ізольований набір тестів у [`tests/test_tickets.py`](../tests/test_tickets.py) та [`tests/test_comments.py`](../tests/test_comments.py) (`29 passed`, `ruff` 0 помилок); провів рев'ю патча `lab02-ai-draft` і змін Skill `v0 -> v1`.

---

## 7. Посилання на всі артефакти ЛР2 та Git-версії

### Програмна реалізація та тести
* Точка входу та фабрика `create_app(db_path)`: [`app/main.py`](../app/main.py)
* База даних SQLite, seed-довідник та параметризовані запити: [`app/database.py`](../app/database.py)
* Вхідні/вихідні Pydantic-схеми: [`app/schemas.py`](../app/schemas.py)
* Бізнес-правила, матриця 4x4 та предикати фільтрації: [`app/services.py`](../app/services.py)
* Маршрути REST API та залежність `X-User-Id`: [`app/routes.py`](../app/routes.py)
* Тестова фікстура `tmp_path` та набір приймальних тестів: [`tests/conftest.py`](../tests/conftest.py), [`tests/test_tickets.py`](../tests/test_tickets.py), [`tests/test_comments.py`](../tests/test_comments.py)

### Skill, документація, журнали та відеозахист
* Skill `tracker-slice` (версія `v1`) та карта зрізів: [`.agents/skills/tracker-slice/SKILL.md`](../.agents/skills/tracker-slice/SKILL.md), [`.agents/skills/tracker-slice/references/slices.md`](../.agents/skills/tracker-slice/references/slices.md)
* Звіт ЛР2: [`docs/lab-02.md`](./lab-02.md)
* Протокол мікроексперименту (Крок 6): [`docs/experiment-lr2.csv`](./experiment-lr2.csv)
* Матриця простежуваності (оновлена реальними тестами, 100%): [`docs/traceability.csv`](./traceability.csv)
* Зведений журнал AI-взаємодій (`AI-07..AI-09`): [`docs/ai-log.md`](./ai-log.md)
* Інструкція встановлення, запуску й тестування: [`README.md`](../README.md) і [`requirements-lock.txt`](../requirements-lock.txt)
* Текст озвучки для відеозахисту ЛР2: [`docs/lr2_video_script.md`](./lr2_video_script.md)

### Ключові Git-коміти та теги
* `2388556` (`lab01-spec`) — базова специфікація ЛР1, `.gitignore` та `requirements-lock.txt`
* `ded10ef` (`lab02-skill-v0`) — первинний Skill `tracker-slice` `v0` до першого коміту коду
* `906a56a` — каркас FastAPI (`GET /health`) та ініціалізація SQLite seed
* `5593498` — зріз A (заявки) та зріз C (коментарі)
* `edfe039` (`lab02-ai-draft`) — первинний AI-патч зрізу B (`PATCH` полів, виконавець, матриця 4x4)
* `45e95e0` — зріз D (фільтри `AND`) та повний набір тестів `pytest`
* `721e4ab` — оновлення Skill `tracker-slice` до `v1`
* `3f4bf4b` — підсумкове рев'ю: `BEGIN IMMEDIATE` транзакції, закриття з'єднань, статичний SQL (`0` у `bandit`), ізоляція `data/app.db` через `lifespan`, додаткові тести (`29 passed`)
* фінальний коміт із документацією та звітом позначається тегом **`lab02-implemented`**
