---
type: spec
title: MVP-архітектура (Фаза 0) — цикл «міт → мої задачі» для LEAF
description: Архітектурна специфікація walking-skeleton — календар-дзеркало → тригер за часом → Fireflies → grounded-пропозиція → апрув у Telegram → запис у памʼять/беклог LEAF. В1 (локально, file-first).
tags: [architecture, mvp, spec]
timestamp: 2026-07-10T00:00:00Z
---

# MVP-архітектура (Фаза 0) — цикл «міт → мої задачі» для LEAF

> Вихід брейнштормінгу (див. [`../product/product-brief.md`](../product/product-brief.md) і рішення D1–D15 у [`../decisions/log.md`](../decisions/log.md)). Наступний крок після узгодження — план впровадження (`superpowers:writing-plans`) у `docs/plans/`.

## 1. Мета й межа (scope)

**Мета:** довести один наскрізний ланцюг для **одного проєкту (LEAF)** — після завершення мітингу асистент сам приносить у Telegram grounded-пропозицію: що зберегти в памʼять LEAF і які **задачі ПМа** з цього випливають; на апрув — записує їх локально.

**Входить у MVP:**
- Тригер = **MD-дзеркало календаря** LEAF (наповнюється pull-sync-ом).
- Джерело контенту = **Fireflies** (транскрипт).
- Вихід = оновлення памʼяті LEAF + **задачі ПМа** у беклог (з квадрантом пріоритету).
- Канал апруву = **Telegram-бот** (діктовка на iPhone — на рівні пристрою).

**НЕ входить (відкладено, D-фази):** запис у Google Calendar / Plan-флоу (Фаза 1), кілька Google-акаунтів (Фаза 1), записи в Jira та executor-сабагенти (Фаза 2–3), Slack/email, голосовий вихід, кілька проєктів. У MVP — **нуль зовнішніх записів**.

## 2. Принципи (з контракту довіри)

- **Propose, don't execute** — жоден запис (навіть локальний у беклог) не відбувається до апруву.
- **Cite-or-abstain** — кожна задача/факт має `source` (Fireflies id + тайм-код) або позначку «джерела нема».
- **Coverage-flag** — якщо календар каже «міт був», а транскрипту в Fireflies нема → асистент прямо про це повідомляє.
- **Ізоляція проєкту** — обробка бачить лише namespace `context/leaf/`.
- **Ідемпотентність** — оброблені міти позначаються; повтор не дублює.

## 3. Потік даних (крок за кроком)

```
[заплановане завдання, кожні ~10–15 хв, робочі години]
  1. CALENDAR-SYNC: читає LEAF Google Calendar (MCP) → переписує context/leaf/calendar.md
  2. TRIGGER: у calendar.md шукає міти, де (кінець + буфер ~5–10 хв) вже минув
              і яких нема в context/.processed.md
  3. Для кожного такого міта:
     a. FETCH: тягне транскрипт із Fireflies (MCP) за назвою/часом/учасниками
        - транскрипт ще не готовий → лишити на наступний прохід (retry)
        - транскрипту нема зовсім (через N хв) → COVERAGE-FLAG у Telegram, позначити processed=flagged
     b. COMPILE (мозок): вантажить памʼять LEAF (progressive disclosure по index)
        → формує grounded-пропозицію (памʼять-дифф + задачі ПМа + опційні дії)
     c. NOTIFY: шле пропозицію в Telegram
  4. APPROVE (людина, асинхронно): apruv / edit / reject реплаєм
  5. WRITE (на apruv): дописати беклог/inbox, оновити knowledge (+log.md),
              позначити міт у .processed.md
```

## 4. Компоненти

| # | Компонент | Роль | Реалізація в MVP (В1) |
|---|---|---|---|
| C1 | **Calendar-sync** | тримає `calendar.md` актуальним | локальне заплановане завдання читає календар (Google Calendar MCP) і переписує mirror. *Push (events.watch) — апгрейд на В2.* |
| C2 | **Trigger-watcher** | детекція «міт завершився» | читає `calendar.md` за часом; черга оброблюваних мітів |
| C3 | **Brain — `pm-meeting-capture`** | транскрипт → grounded-пропозиція | проєктний скіл; перевикористовує логіку `meeting-followup-leafio` |
| C4 | **Approval channel** | доставка + апрув | Telegram-бот (send + reply) |
| C5 | **Writer** | запис на апрув | дописує файли `context/leaf/*`, оновлює `.processed.md` |

## 5. Розкладка памʼяті (runtime, під `context/`)

```
context/
├── projects.yaml            # реєстр проєктів (мапінг проєкт↔джерела)
├── inbox.md                 # універсальна точка приземлення (неоднозначне лишається тут)
├── personal/
│   └── backlog.md           # персональні задачі ПМа
├── leaf/
│   ├── index.md             # карта памʼяті LEAF (OKF)
│   ├── calendar.md          # MD-дзеркало LEAF-календаря (тригер)
│   ├── backlog.md           # задачі ПМа по LEAF
│   └── knowledge/           # OKF-концепти ЗНАНЬ
│       ├── index.md
│       ├── decisions.md
│       ├── business-logic.md
│       ├── events.md
│       └── entities.md
└── .processed.md            # ledger оброблених мітів (дедуп)
```

**Знання ≠ задачі:** `knowledge/` — OKF-концепти (стабільні знання); `backlog.md` / `inbox.md` / `calendar.md` / `.processed.md` — мінливий стан (списки, не OKF).

### Формати

**`projects.yaml`**
```yaml
projects:
  leaf:
    google_calendar_id: "<leaf-calendar-id>"
    fireflies_match:            # як упізнати LEAF-міт у Fireflies
      title_contains: ["LEAF", "Leafio"]
      participants: ["@leafio.*"]
    aliases: ["Leafio", "LEAF"]
```

**`context/leaf/calendar.md`** (дзеркало)
```md
- 2026-07-11 15:00–15:30 | LEAF weekly sync | status: ended    | transcript: fireflies/<id> | processed: yes
- 2026-07-14 11:00–11:30 | LEAF planning    | status: upcoming | transcript: —              | processed: —
```

**`context/leaf/backlog.md`** (задача ПМа)
```md
- [ ] Уточнити в клієнта бізнес-логіку розрахунку Y
      priority: urgent-important | proj: leaf | due: 2026-07-14
      source: fireflies/<id>@00:14:22 | scheduled: —
```
`priority ∈ {urgent-important, important, urgent-delegate, later}` (матриця Ейзенхауера).

**`context/.processed.md`** (ledger)
```md
- fireflies/<id> | 2026-07-11 15:00 LEAF weekly sync | processed: 2026-07-11T15:12Z | result: 3 tasks, mem updated
```

## 6. Тригер: чому pull-sync у В1 і seam на В2

Мозок **завжди читає лише `calendar.md`**. Як цей файл наповнюється — деталь, схована за абстракцією:
- **В1 (зараз):** C1 pull-sync-ом читає календар кожні ~10–15 хв і переписує mirror. Локально, без публічної адреси.
- **В2 (апгрейд):** справжня push-підписка Google (`events.watch`) миттєво дописує зміни в mirror; потребує публічного приймача + щотижневого поновлення каналу.

Перехід В1→В2 = підміна C1; C2–C5 і мозок **не міняються**. Це і є agency-ready seam (D2).

## 7. Зовнішні залежності

- **Fireflies MCP** — є ✅.
- **Google Calendar MCP** — **додати** (для C1). Multi-account (D12) — пізніша фаза; у MVP один LEAF-календар.
- **Telegram-бот** — створити (token через BotFather), send + reply.
- **Планувальник** — Claude Code Desktop scheduled task / cron (В1; потребує ввімкненого Mac у робочі години — прийнятно для MVP).

## 8. Критерії готовності MVP (acceptance)

Given реальний LEAF-міт із транскриптом у Fireflies,
When він завершився за `calendar.md` (кінець + буфер),
Then протягом кількох хвилин у Telegram приходить пропозиція, що містить:
- (a) **памʼять-дифф** — лише факти з транскрипту, кожен із тайм-кодом;
- (b) **1–3 задачі ПМа** — кожна з квадрантом пріоритету і `source`;
- (c) **опційні дії** (якщо є скіл+конектор) — лише як пропозиція.

And на **апрув** задачі зʼявляються в `context/leaf/backlog.md`, `knowledge/*` оновлюється (+`log.md`), міт позначено в `.processed.md`;
And повторний прохід планувальника **не дублює** вже оброблений міт;
And LEAF-міт **без запису** у Fireflies → **coverage-flag** у Telegram, а не тиша.

## 9. Ризики / що вирішити в плані

1. **Таймінг Fireflies** — транскрипт готовий не миттєво; C3 має коректно робити retry, а не хибити «нема запису».
2. **Telegram setup** — токен, зберігання, приймання реплаїв (long-poll) — крок плану.
3. **Планувальник у В1** — Mac має бути ввімкнений; ранкові/вечірні брифи (потребують always-on) — поза MVP.
4. **Google Calendar MCP** — вибір конкретного сервера й авторизація (один акаунт у MVP).
5. **Формат `source`-ref** — стабільний ідентифікатор Fireflies + тайм-код — зафіксувати у плані.

## 10. Наступний крок

Після апруву цієї спеки — `superpowers:writing-plans` → план впровадження у `docs/plans/` (з розбивкою на TDD-кроки: спершу тонкий ланцюг C3+C5 на одному транскрипті, далі C1/C2 календар-тригер, далі C4 Telegram).
