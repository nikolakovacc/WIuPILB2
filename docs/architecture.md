# Архітектура системи IT Helpdesk

> **Належність документа:** Лабораторна робота №1 (`ЛР1`, `lab01-spec`) | **Проєкт:** IT Helpdesk | **Єдине джерело вимог:** [`docs/requirements.md`](./requirements.md)

Цей документ описує компонентну структуру, модель сутностей бази даних і ключові архітектурні рішення (ADR) для локального REST-сервісу **IT Helpdesk** на основі єдиного джерела бізнес-правил у `docs/requirements.md`.

## 1. Мінімальна архітектура та розподіл відповідальностей

Сервіс побудовано за багатошаровою модульною архітектурою в межах одного процесу FastAPI із чітким відокремленням транспортного рівня HTTP, валідації схем, чистої доменної логіки, SQLite-сховища та майбутньої точки підключення AI-класифікатора (ЛР4).

```mermaid
flowchart TD
    Client["REST Client / Swagger UI / pytest"] -->|"HTTP Request + X-User-Id"| Routes["HTTP Routes & Error Mapper (app/routes)"]
    Routes <-->|"DTO Validation & Serialization"| Schemas["Pydantic Schemas (app/schemas)"]
    Routes -->|"Typed Domain Calls + Current User"| Service["Domain Service Layer (app/services)"]
    Service -->|"Atomic SQL Transactions"| DB["SQLite Repository & Storage (app/repositories, app/db.py)"]
    Service -.->|"LR4 Only: Read-Only Triage Port"| AIPort["AI Triage Port (app/ai/triage.py)"]
    AIPort -.->|"LR4 Adapter"| LLM["External LLM / Local Classifier"]
```

### Відповідальність компонентів

| Компонент | Модуль у проєкті (ЛР2) | Зона відповідальності | Чого компонент НЕ робить |
| :--- | :--- | :--- | :--- |
| **HTTP Routes & Error Mapper** | `app/routes/health.py`, `users.py`, `tickets.py`, `comments.py`, `app/errors.py` | Реєструє маршрути REST API, зчитує сирий заголовок `X-User-Id` через залежність `get_current_user`, передає керування у `service` та перехоплює як доменні винятки, так і FastAPI `RequestValidationError`, уніфікуючи всі відповіді `401`, `403`, `404`, `409`, `422` до формату `{"error": {"code", "message"}}`. | Не виконує SQL-запитів, не містить перевірок переходів статусів або предикатів фільтрації. |
| **Pydantic Schemas** | `app/schemas/` | Перевіряє типи вхідних даних, виконує `trim` крайніх пробілів, контролює межі довжини й переліки `enum`, забороняє невідомі поля (`extra="forbid"`) та розрізняє відсутнє поле і `null` у `PATCH`. | Не звертається до БД і не приймає рішень про права ролей чи дозволені переходи станів. |
| **Domain Service Layer** | `app/services/ticket_service.py` | Реалізує всі бізнес-правила з `docs/requirements.md`: ізоляцію `Employee` (`BR-13`), перевірку прав `IT Specialist` та призначеного `assignee` (`BR-06`, `BR-08`), матрицю станів 4x4 (`BR-08.1`), предикат `Important` (`BR-09.1`), перевірку ролі `assignee_id` та атомарність оновлень. | Не залежить від об'єктів `Request`/`Response` фреймворку FastAPI і не викликає LLM під час CRUD-операцій. |
| **SQLite Repository & Storage** | `app/db.py`, `app/repositories/` | Ініціалізує схему SQLite з `PRAGMA foreign_keys = ON`, заповнює seed-довідник 4 користувачів, виконує параметризовані SQL-запити з детермінованим сортуванням `ORDER BY created_at ASC, id ASC` у межах транзакції. | Не дублює рольову авторизацію та не формує HTTP-відповідей. |
| **AI Triage Extension Point (ЛР4)** | `app/ai/triage.py` | Визначає абстрактний протокол `TriageAdvisorPort` із методом `suggest_triage(subject: str, description: str) -> TriageSuggestion`, що повертає рекомендовані `category`, `priority` та короткий `summary`. | Не має доступу до `SQLite Repository`, не змінює записи у таблиці `tickets` і не викликається у ЛР2-ЛР3 (`FR-08`, `BR-12`). |

## 2. Модель сутностей даних

Модель даних містить 3 персистентні таблиці у SQLite (`users`, `tickets`, `comments`) та 1 неперсистентну структуру відповіді рекомендації `TriageSuggestion` (резерв для ЛР4). Таблиці вкладень (`US-09 Deferred`) та аудит-історії змін (`BR-11`) не створюються.

```mermaid
classDiagram
    class User {
        +int id PK
        +string name
        +UserRole role
    }
    class Ticket {
        +int id PK
        +string subject
        +string description
        +TicketCategory category
        +TicketStatus status
        +TicketPriority priority
        +int author_id FK
        +int? assignee_id FK
        +datetime created_at
    }
    class Comment {
        +int id PK
        +int ticket_id FK
        +int author_id FK
        +string text
        +datetime created_at
    }
    class TriageSuggestion {
        <<DTO, LR4 non-persistent>>
        +TicketCategory recommended_category
        +TicketPriority recommended_priority
        +string summary
        +bool applied
    }

    User "1" --> "0..*" Ticket : creates (author_id)
    User "0..1" --> "0..*" Ticket : assigned to (assignee_id)
    Ticket "1" --> "0..*" Comment : contains (ticket_id)
    User "1" --> "0..*" Comment : writes (author_id)
    Ticket ..> TriageSuggestion : input text for advice (LR4)
```

Повні обмеження полів, типи, допустимість `null` та правила нормалізації визначені у розділі 6.1 файлу `docs/requirements.md`.

## 3. Записи архітектурних рішень (Architecture Decision Records)

### ADR-01: Локальне сховище SQLite та ідентифікація актора через заголовок `X-User-Id`

* **Контекст:** Сервіс IT Helpdesk розробляється як навчальний внутрішній застосунок з обов'язковим збереженням заявок і коментарів після перезапуску (`FR-07`, `NFR-03`) та суворою рольовою ізоляцією між `Employee` і `IT Specialist` (`BR-01`, `BR-06`, `BR-08`, `BR-13`). Водночас реєстрація, паролі, сесії, OAuth/Active Directory та контейнеризація БД виключені з обсягу (`docs/requirements.md`, розділ 1.2).
* **Розглянуті варіанти:**
  1. *PostgreSQL у Docker + JWT/сесійна автентифікація з паролями:* наближено до промислової експлуатації, але порушує межі проєкту, ускладнює локальний запуск однією командою та додає позапланові маршрути логіну.
  2. *Зберігання у пам'яті процесу (in-memory dict) + передача `user_id` у тілі кожного POST/PATCH запиту:* не задовольняє вимогу персистентності після перезапуску (`FR-07`) і не дозволяє ізолювати `GET`-запити (`GET /tickets`, `GET /tickets/{id}`).
  3. *Файлова БД SQLite із попередньо наповненим довідником `users` (`1..4`) + передача контексту користувача у заголовку `X-User-Id`:* файлове збереження в стандартній бібліотеці Python/SQLite з конфігурованим шляхом до БД (окремий `tmp_path` для `pytest`) і перевіркою заголовка у єдиній FastAPI-залежності `get_current_user`.
* **Обране рішення:** Обрано варіант 3 (SQLite з `PRAGMA foreign_keys = ON` та ідентифікація поточного користувача за HTTP-заголовком `X-User-Id`).
* **Причина:** Забезпечує відтворюваний локальний запуск без зовнішніх сервісів, повну ізоляцію тестової БД від робочої (`NFR-03`) і чистоту DTO-схем запитів (ідентифікатор актора не змішується з бізнес-полями заявки та однаково працює для `GET`, `POST` і `PATCH`).
* **Наслідки та обмеження:** Заголовок `X-User-Id` не підтверджує особу користувача криптографічно, тому сервіс призначений лише для локального середовища. SQLite обмежує конкурентний запис одним локальним процесом. У майбутньому перехід на повноцінний SSO/JWT потребуватиме заміни лише функції `get_current_user` у шарі `routes` без змін у `service` та схемі БД.

### ADR-02: Ізоляція рекомендаційного AI-класифікатора за портом без права запису в БД

* **Контекст:** Згідно з `FR-08` та `US-10`, у ЛР4 система має допомагати визначати категорію (`Hardware`, `Software`, `Access`), пріоритет і короткий підсумок звернення за його текстом. За правилом `BR-12` рекомендація не може автоматично змінювати поля заявки без дії людини, а за `NFR-05` увесь базовий облік заявок (`FR-01`..`FR-07`) мусить стабільно працювати за повної недоступності LLM.
* **Розглянуті варіанти:**
  1. *Синхронний виклик LLM всередині `POST /tickets` із автоматичним заповненням `category` і `priority`:* прямо порушує `BR-04` (початковий пріоритет `Not Set`), `BR-06` (право встановлення пріоритету лише у `IT Specialist`), `BR-12` та робить створення заявки залежним від мережевих збоїв і затримок LLM.
  2. *Фоновий воркер, який асинхронно перезаписує `priority` та `category` у SQLite після створення заявки:* порушує `BR-12` та створює стан гонитви з ручними діями `IT Specialist`.
  3. *Відокремлений порт `TriageAdvisorPort` (`app/ai/triage.py`), який приймає лише текст (`subject`, `description`) і повертає неперсистентний об'єкт `TriageSuggestion` на окремому read-only сценарії:* AI-компонент не імпортує репозиторій БД і не викликається у транзакціях `POST`/`PATCH`.
* **Обране рішення:** Обрано варіант 3 (повна ізоляція AI-компонента за read-only портом `TriageAdvisorPort` без доступу до рівня збереження даних).
* **Причина:** Гарантує 100% працездатність і швидкість базового CRUD при вимкненій або недоступній LLM (`NFR-01`, `NFR-05`), зберігає незмінність бізнес-правил `BR-04`, `BR-06`, `BR-12` та дозволяє в ЛР4 легко підміняти реальний LLM-адаптер детермінованим стабом у тестах.
* **Наслідки та обмеження:** Для фактичного застосування рекомендованої категорії чи пріоритету `IT Specialist` повинен явно виконати стандартний запит `PATCH /tickets/{id}`. Під час реалізації ЛР4 помилки чи таймаути зовнішньої LLM локалізуються виключно в рекомендаційному маршруті та не впливають на жоден із маршрутів ЛР1-ЛР3.
