# IT Helpdesk — Навчальний репозиторій (ПЗ UX/UI + ЛР1 + ЛР2)

Єдиний наскрізний репозиторій навчального проєкту **IT Helpdesk** (внутрішня система обліку та обробки технічних звернень співробітників). Репозиторій містить результати **Практичного заняття з UX/UI**, **Лабораторної роботи №1** (`lab01-spec`) та **Лабораторної роботи №2** (`lab02-implemented`).

---

## Частина 0. Лабораторна робота №2: Реалізація REST API на FastAPI + SQLite (`lab02-implemented`)

* **Підсумковий звіт ЛР2:** [`docs/lab-02.md`](./docs/lab-02.md)
* **Сценарій та текст для відеозахисту ЛР2:** [`docs/lr2_video_script.md`](./docs/lr2_video_script.md)
* **Skill для вертикальних зрізів:** [`.agents/skills/tracker-slice/SKILL.md`](./.agents/skills/tracker-slice/SKILL.md) (версія `v1`) та [`.agents/skills/tracker-slice/references/slices.md`](./.agents/skills/tracker-slice/references/slices.md)
* **Протокол мікроексперименту (Крок 6):** [`docs/experiment-lr2.csv`](./docs/experiment-lr2.csv)
* **Оновлена матриця тестів (`100%` FR-01..FR-07) і AI-журнал:** [`docs/traceability.csv`](./docs/traceability.csv), [`docs/ai-log.md`](./docs/ai-log.md)
* **Код сервісу (`app/`) та приймальні тести (`tests/`):** [`app/main.py`](./app/main.py), [`app/database.py`](./app/database.py), [`app/schemas.py`](./app/schemas.py), [`app/services.py`](./app/services.py), [`app/routes.py`](./app/routes.py), [`tests/conftest.py`](./tests/conftest.py), [`tests/test_tickets.py`](./tests/test_tickets.py), [`tests/test_comments.py`](./tests/test_comments.py)

### Швидкий старт (Python 3.15.2)

```powershell
# 1. Створення віртуального середовища та встановлення зафіксованих залежностей
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

# 2. Локальний запуск сервісу (без прив'язки до публічного інтерфейсу)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1

# 3. Запуск приймальних тестів (тимчасова БД через tmp_path) та лінтера
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I
```

### Приклад запиту до API

```powershell
# Створення заявки від імені Employee (Olena Koval, X-User-Id: 1)
curl -X POST http://127.0.0.1:8000/tickets `
  -H "Content-Type: application/json" `
  -H "X-User-Id: 1" `
  -d '{"subject":"Printer offline","description":"Room 204 printer does not respond","category":"Hardware"}'
```

**Навчальні обмеження:**
* Ідентифікація користувача виконується навчальним заголовком `X-User-Id` за seed-довідником `1..4` (без паролів, сесій чи OAuth).
* Вимога `FR-08` (AI-рекомендації тріажу) зарезервована під ЛР4 і в ЛР2 не реалізується.

---

## Карта структури репозиторію: де лежить ПЗ, де ЛР1, а де ЛР2

| Шлях у репозиторії | Належність | Пояснення |
| :--- | :--- | :--- |
| [`app/`](./app), [`tests/`](./tests), [`requirements-lock.txt`](./requirements-lock.txt) | **Тільки `ЛР2` (`lab02-implemented`)** | Локальний REST-сервіс на FastAPI + SQLite (`10` маршрутів), зафіксовані залежності та `29` ізольованих тестів `pytest` |
| [`.agents/skills/tracker-slice/`](./.agents/skills/tracker-slice) | **Тільки `ЛР2` (`lab02-implemented`)** | Skill `tracker-slice` версії `v1` ([`SKILL.md`](./.agents/skills/tracker-slice/SKILL.md)) та карта вертикальних зрізів [`references/slices.md`](./.agents/skills/tracker-slice/references/slices.md) |
| [`docs/lab-02.md`](./docs/lab-02.md), [`docs/experiment-lr2.csv`](./docs/experiment-lr2.csv), [`docs/lr2_video_script.md`](./docs/lr2_video_script.md) | **Тільки `ЛР2` (`lab02-implemented`)** | Звіт ЛР2, протокол мікроексперименту (Крок 6) та покадровий текст озвучки відеозахисту |
| [`source/requirements.md`](./source/requirements.md) | **Спільне (`ПЗ` + `ЛР1` + `ЛР2`)** | Незмінна вихідна бізнес-специфікація IT Helpdesk (`[S1]`), від якої стартували і макети в ПЗ, і технічний контракт у ЛР1 |
| [`README.md`](./README.md), [`docs/traceability.csv`](./docs/traceability.csv), [`docs/ai-log.md`](./docs/ai-log.md) | **Спільне (`ЛР1` + `ЛР2`)** | Навігація, матриця простежуваності (оновлена реальними тестами в ЛР2) та зведений AI-журнал |
| [`docs/requirements.md`](./docs/requirements.md), [`docs/architecture.md`](./docs/architecture.md), [`docs/api-contract.md`](./docs/api-contract.md), [`docs/lab-01.md`](./docs/lab-01.md) | **Тільки `ЛР1` (`lab01-spec`)** | Специфікація вимог, архітектура, REST API контракт та звіт для ЛР1 |
| [`logs/ai_interactions_lr1/`](./logs/ai_interactions_lr1/) | **Тільки `ЛР1` (`lab01-spec`)** | Повні індивідуальні діалоги з LLM (`AI-01..AI-06`) від кожного учасника бригади як доказ відтворюваності ЛР1 |
| `docs/01_Input_Pack_v1.0.md` .. `docs/06_Figma_Prompts_and_Review_Report_v1.0.md`, `docs/drafts/` | **Тільки `ПЗ (UX/UI)`** | Артефакти та чернетки практичного заняття з проєктування UX/UI-макета |
| `logs/Decision_Log.md`, `logs/AI_Interaction_Log.md`, `logs/Defect_and_Change_Log.md`, `logs/ai_interactions/` | **Тільки `ПЗ (UX/UI)`** | Журнали рішень (`D-01..D-08`), дефектів і повні діалоги практичного заняття з UX/UI |
| `screenshots/`, `IT Helpdesk - UX_UI MVP*.fig`, `IT Helpdesk - UX_UI MVP*.png` | **Тільки `ПЗ (UX/UI)`** | Файли Figma та пофреймові скріншоти макета до і після ручних правок |

---

## Частина 1. Лабораторна робота №1: Вимоги, архітектура та API-контракт (`lab01-spec`)

* **Відеозапис захисту ЛР1 (YouTube):** [Переглянути відео на YouTube](https://youtu.be/v1LqfETng60)
* **Підсумковий звіт ЛР1:** [`docs/lab-01.md`](./docs/lab-01.md)

### Розподіл ролей бригади у ЛР1 (із ротацією відносно UX/UI практикуму)

| Учасник | Роль у ЛР1 | Основні артефакти та етапи | Перехресне рев'ю (Крок 5) |
| :--- | :--- | :--- | :--- |
| **Солоха Данило** | Інженер вимог та User Stories | Аналіз неоднозначностей (`CLR-01..02`), сесія `AI-01`, `FR-01..08`, `BR-01..13`, `US-01..10` у [`docs/requirements.md`](./docs/requirements.md) | Рев'ю архітектури та API-контракту (`REV-03`, `REV-04`) |
| **Зінченко Нікіта** | Архітектор контракту даних і станів | Сесії `AI-02` та `AI-06`, `NFR-01..05`, таблиця 17 полів, матриця переходів 4x4, 6 правил `PATCH` у [`docs/requirements.md`](./docs/requirements.md) | Рев'ю граничних умов `PATCH`, кодів `401/422` і фільтрів (`REV-05`, `REV-06`) |
| **Долгополов Ярослав** | Системний архітектор та автор API/тестів | Сесії `AI-03..05`, [`docs/architecture.md`](./docs/architecture.md) (`ADR-01`, `ADR-02`), [`docs/api-contract.md`](./docs/api-contract.md), [`docs/traceability.csv`](./docs/traceability.csv), звіт [`docs/lab-01.md`](./docs/lab-01.md) | Рев'ю узгодженості User Stories та внутрішніх посилань `AC` (`REV-01`, `REV-02`) |

### Основні артефакти ЛР1 (`docs/` та `logs/ai_interactions_lr1/`)

| Артефакт | Призначення та зміст |
| :--- | :--- |
| [`docs/requirements.md`](./docs/requirements.md) | Єдине джерело істини: межі MVP, довідник 4 користувачів, `FR-01..FR-08`, `BR-01..BR-13`, `US-01..US-10` (20 AC), `NFR-01..NFR-05`, журнал рішень `CLR-01..CLR-10`, формальний контракт полів, матриця 4x4 та правила `PATCH` |
| [`docs/architecture.md`](./docs/architecture.md) | 4-шарова архітектура FastAPI + SQLite, модель сутностей, точка розширення `TriageAdvisorPort` для ЛР4, `ADR-01` та `ADR-02` |
| [`docs/api-contract.md`](./docs/api-contract.md) | Специфікація 10 маршрутів REST API, єдиний конверт помилок `401/403/404/409/422` та 20 валідних JSON-прикладів |
| [`docs/traceability.csv`](./docs/traceability.csv) | Матриця простежуваності `FR -> US/AC -> API -> Future Test` (21 сценарій `pytest`, покриття `FR-01..FR-07` становить `100%`) |
| [`docs/ai-log.md`](./docs/ai-log.md) | Зведений журнал взаємодії з моделями Gemini Hydrogen та Gemini Neon у середовищі Antigravity (`AI-01..AI-06`) із посиланнями на повні діалоги |
| [`logs/ai_interactions_lr1/Solokha_Danylo_LR1_AI_Log.md`](./logs/ai_interactions_lr1/Solokha_Danylo_LR1_AI_Log.md) | Повний діалог `AI-01` (Солоха Данило: аналіз неоднозначностей, прийняті та відхилені пропозиції) |
| [`logs/ai_interactions_lr1/Zinchenko_Nikita_LR1_AI_Log.md`](./logs/ai_interactions_lr1/Zinchenko_Nikita_LR1_AI_Log.md) | Повні діалоги `AI-02` та `AI-06` (Зінченко Нікіта: контракт даних, відхилення `priority = null`, фінальний аудит) |
| [`logs/ai_interactions_lr1/Dolhopolov_Yaroslav_LR1_AI_Log.md`](./logs/ai_interactions_lr1/Dolhopolov_Yaroslav_LR1_AI_Log.md) | Повні діалоги `AI-03`, `AI-04`, `AI-05` (Долгополов Ярослав: архітектура/API, перехресне рев'ю чернеток `v0.1`, матриця тестів) |
| [`docs/lab-01.md`](./docs/lab-01.md) | Короткий підсумковий звіт ЛР1, розбір верифікації AI та таблиця перехресної перевірки `REV-01..REV-06` |

---

## Частина 2. Практичне заняття: UX/UI Design & Verification

Репозиторій також містить повний комплект артефактів проєктування, формалізації, генерації та верифікації low-fidelity UX/UI-макета для внутрішньої вебсистеми **IT Helpdesk** (Release MVP: `US-01..US-08`, 37 Acceptance Criteria). Роботу виконано за маршрутом «від специфікації до перевіреного UX/UI-макета» з використанням моделей **Gemini 3.8 Flash** і **4 Argon** (на різних рівнях міркування) та **Figma Agent** (Starter Plan).

## Склад бригади та розподіл відповідальності

| Учасник | Роль у проєкті | Основна зона відповідальності (етапи) | Роль рецензента (Peer Review) |
| :--- | :--- | :--- | :--- |
| **Солоха Данило** | Аналітик вимог та фінальний аудитор | **G1** (створення `Input Pack v0.1` → `v1.0`), **G6** (фінальний аудит макета за скріншотами `Review Report`) | **Контроль B** (перевірка `Screen Map` та `Screen Contracts` перед генерацією Figma) |
| **Долгополов Ярослав** | UX-архітектор та автор контрактів екранів | **Decision Log** (`D-01..D-08`), **G2** (`Screen Map`), **G3** (`Screen Contracts` + `Traceability` на 37 AC + тест-кейси `T-01..T-10`), **G4** (`Plan Review`) | **Контроль C** (перевірка самодостатності англомовного `Figma Brief v1.0`) |
| **Зінченко Нікіта** | Інженер Figma-брифа та верифікатор макета | **G5** (`05_Figma_Brief_v1.0.md`), **F1 + Ручний резервний маршрут після ліміту** (генерація в Figma Agent, ручний compliance review та точкові правки в Figma) | **Контроль A** (звірка повноти `Input Pack` із вихідною специфікацією `requirements.md`) |

## Посилання на Figma Design Files, відеодемонстрацію та скріншоти (ДО і ПІСЛЯ правок)

* **Figma File (View Access):** [IT Helpdesk - UX/UI MVP (Figma)](https://www.figma.com/design/aJ1vPM7Cig4MQZB6Ad0SVl/IT-Helpdesk---UX-UI-MVP?t=GPIQzaaOTqsOOqKk-1)
* **Відеозапис захисту / демонстрації (YouTube):** [Переглянути відео на YouTube](https://www.youtube.com/watch?v=PExLGBbTa7M)
* **Локальні файли Figma у репозиторії:**
  * **ДО правок (F1 Before Review):** [`IT Helpdesk - UX_UI MVP.fig`](./IT%20Helpdesk%20-%20UX_UI%20MVP.fig) та повний знімок [`IT Helpdesk - UX_UI MVP.png`](./IT%20Helpdesk%20-%20UX_UI%20MVP.png)
  * **ПІСЛЯ правок (F2 After Review):** [`IT Helpdesk - UX_UI MVP Edited.fig`](./IT%20Helpdesk%20-%20UX_UI%20MVP%20Edited.fig) та повний знімок [`IT Helpdesk - UX_UI MVP Edited.png`](./IT%20Helpdesk%20-%20UX_UI%20MVP%20Edited.png)
* **Пофреймові PNG-скріншоти (`S-01`, `S-02-A..D`, `M-01`, `S-03`, `REF-01`):**
  * **ДО правок (`before_review`):** [`screenshots/before_review/`](./screenshots/before_review/) (містять первинні дефекти генерації `DEF-FIG-01..03`)
  * **ПІСЛЯ правок (`after_review`):** [`screenshots/after_review/`](./screenshots/after_review/) (фінальна виправлена версія для аудиту G6)
* **Примітка щодо ліміту Figma Starter та прототипування (`D-08`):** Після першої повної генерації `F1` спрацював денний ліміт кредитів безкоштовного плану Figma Starter. Тому перевірка відповідності (F2-checklist), точкові правки та `Change Report` виконані за ручним резервним маршрутом. Інтерактивний клікабельний прототип за умовами завдання не вимагався (`D-08`).

## Навігація по артефактах репозиторію (Вихідні чернетки, Фінальні документи та 3 види журналів)

### 1. Специфікація та проєктні документи (`source/`, `docs/drafts/`, `docs/`)

| Шлях у репозиторії | Назва документа | Етап | Статус |
| :--- | :--- | :--- | :--- |
| [`source/requirements.md`](./source/requirements.md) | Вихідна специфікація вимог **IT Helpdesk** (незмінне джерело `[S1]`) | Крок 0 | Baseline |
| [`docs/drafts/01_Input_Pack_v0.1.md`](./docs/drafts/01_Input_Pack_v0.1.md) | Первинна AI-вибірка `Input Pack v0.1` **ДО виправлення** (`DEF-G1-01..03`) | G1 (Draft) | DRAFT v0.1 |
| [`docs/01_Input_Pack_v1.0.md`](./docs/01_Input_Pack_v1.0.md) | Виправлений UX/UI Design Input Pack + Source Check (8 US, 37 AC, BR-01..12, NFR-01..04, Q-01..06) | G1 + Контроль A | APPROVED v1.0 |
| [`docs/drafts/02_Screen_Map_v0.1.md`](./docs/drafts/02_Screen_Map_v0.1.md) | Первинна карта екранів та таблиця переходів **ДО виправлення** (`DEF-PLAN-01`, `DEF-PLAN-03`) | G2 (Draft) | DRAFT v0.1 |
| [`docs/02_Decision_Log_and_Screen_Map_v1.0.md`](./docs/02_Decision_Log_and_Screen_Map_v1.0.md) | Виправлений журнал рішень (`D-01..D-08`), карта екранів (`S-01..S-03`, `M-01`, `REF-01`), переходи (`T-01..T-13`) | G2 + Контроль B | APPROVED v1.0 |
| [`docs/drafts/03_Screen_Contracts_v0.1.md`](./docs/drafts/03_Screen_Contracts_v0.1.md) | Первинні контракти екранів **ДО виправлення** (`DEF-PLAN-01..03`) | G3 (Draft) | DRAFT v0.1 |
| [`docs/03_Screen_Contracts_and_Traceability_v1.0.md`](./docs/03_Screen_Contracts_and_Traceability_v1.0.md) | Виправлені контракти екранів, матриця прав, матриця 3 переходів статусів, Traceability (37 AC) та тести `T-01..T-10` | G3 + Контроль B | APPROVED v1.0 |
| [`docs/04_Plan_Review_v1.0.md`](./docs/04_Plan_Review_v1.0.md) | Критичний аудит плану до запуску Figma + підтвердження розробника | G4 + Контроль B | PLAN READY |
| [`docs/drafts/05_Figma_Brief_v0.9.md`](./docs/drafts/05_Figma_Brief_v0.9.md) | Первинна чернетка англомовного брифу **ДО виправлення** (`DEF-BRIEF-01..02`) | G5 (Draft) | DRAFT v0.9 |
| [`docs/05_Figma_Brief_v1.0.md`](./docs/05_Figma_Brief_v1.0.md) | Виправлений самодостатній англомовний контракт для Figma Agent (UTF-8 Markdown) | G5 + Контроль C | APPROVED v1.0 |
| [`docs/06_Figma_Prompts_and_Review_Report_v1.0.md`](./docs/06_Figma_Prompts_and_Review_Report_v1.0.md) | Лаунчер `F1`, звіт Figma Agent, ручний огляд за F2-чеклістом та фінальний аудит `G6` за скріншотами | F1, Ручний F2, G6 + Контроль D | COMPLETED |

### 2. Журнали (`logs/`)

| Шлях у репозиторії | Тип журналу | Опис вмісту | Статус |
| :--- | :--- | :--- | :--- |
| [`logs/Decision_Log.md`](./logs/Decision_Log.md) | **B1. Decision Log** | Табличний журнал погоджених UX-рішень людини (`D-01..D-08`: `PROPOSED` → `APPROVED`, джерела та змінені артефакти) | VERIFIED |
| [`logs/AI_Interaction_Log.md`](./logs/AI_Interaction_Log.md) | **B2. AI Interaction Log (Зведений)** | Зведена таблиця всіх звернень до ШІ по етапах `G1..G6`, `F1..F2` за всіма полями | VERIFIED |
| [`logs/ai_interactions/Solokha_Danylo_AI_Log.md`](./logs/ai_interactions/Solokha_Danylo_AI_Log.md) | **B2. AI Interaction Log (Учасник №1)** | Повний табличний лог та тексти промптів учасника №1 (Солоха Данило: етапи G1, G6) | VERIFIED |
| [`logs/ai_interactions/Dolhopolov_Yaroslav_AI_Log.md`](./logs/ai_interactions/Dolhopolov_Yaroslav_AI_Log.md) | **B2. AI Interaction Log (Учасник №2)** | Повний табличний лог та тексти промптів учасника №2 (Долгополов Ярослав: етапи G2, G3, G4) | VERIFIED |
| [`logs/ai_interactions/Zinchenko_Nikita_AI_Log.md`](./logs/ai_interactions/Zinchenko_Nikita_AI_Log.md) | **B2. AI Interaction Log (Учасник №3)** | Повний табличний лог, звіт Figma Agent та таблиця ручних правок учасника №3 (Зінченко Нікіта: G5, F1, F2) | VERIFIED |
| [`logs/Defect_and_Change_Log.md`](./logs/Defect_and_Change_Log.md) | **B3. Defect / Change Log** | Наскрізний табличний журнал перевірок, знайдених дефектів та доказів виправлення (`ДО` і `ПІСЛЯ`) по всіх етапах | VERIFIED |
