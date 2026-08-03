---
type: reference
title: Каталог скілів
description: Які скіли доступні в цьому оточенні і коли кожен вживати. Групи — процес (superpowers), продуктові (pm-*/ev-*), QA, утиліти.
tags: [skills, reference]
timestamp: 2026-07-10T00:00:00Z
---

# Каталог скілів

«Скіл» = готовий сценарій дії, який Claude виконує за стандартом. Багато з них викликаються командою `/назва`.

> **Тобі не треба це памʼятати:** Claude обирає потрібний скіл сам. Це довідник, а не список команд для тебе.

## Процес розробки (superpowers) — щоденний стандарт
| Скіл | Коли |
|---|---|
| `brainstorming` | Нова фіча/ідея — перетворити на дизайн |
| `writing-plans` | Є спека → зробити план впровадження |
| `executing-plans` | Виконати готовий план із чекпойнтами |
| `subagent-driven-development` | Виконати незалежні задачі плану паралельно |
| `test-driven-development` | Будь-яка реалізація — тести першими |
| `systematic-debugging` | Баг / несподівана поведінка |
| `verification-before-completion` | Перед «готово/працює» — довести доказами |
| `requesting-code-review` / `receiving-code-review` | Рев'ю перед злиттям / опрацювання зауважень |
| `using-git-worktrees` | Ізоляція ризикованої роботи |
| `finishing-a-development-branch` | Завершити гілку (merge / PR / cleanup) |

## Продуктові скіли ПМа (наявний moat)
| Скіл | Що робить |
|---|---|
| `pm-prd` / `ev-prd` | Створити/оновити PRD |
| `pm-plan` | PRD + контекст → епік + стори (+ опц. Jira) |
| `pm-jira-sync` / `ev-jira-sync` | Синк епіків/сторі у Jira (ідемпотентно = безпечно перезапускати) |
| `pm-mockup` | Мокапи |
| `meeting-followup-leafio` | Самарі/follow-up після daily з Leafio |
| `weekly-presentation-leafio` | Тижнева клієнтська статус-презентація (.pptx) |
| `leaf-monthly-ac` | Місячний AC (акт) з Jira-таймтрекінгу для LEAF |
| `eventyr-product:ev-init` | Бутстрап проєкту під eventyr-workflow |

## QA (за потреби)
`qa-audit`, `qa-init`, `qa-setup`, `test`, `smoke`, `run-tests`, `qa-bug`, `qa-fix-review`, `qa-status`, `pair-test` — тестування та якість.

## Утиліти
| Скіл | Коли |
|---|---|
| `deep-research` | Глибоке багатоджерельне дослідження з перевіркою фактів |
| `code-review` / `simplify` | Рев'ю поточного дифу / чистка коду |
| `verify` | Запустити застосунок і переконатись, що зміна працює |
| `claude-api` | Довідник з Claude API / SDK |
| `update-config` | Налаштування harness (hooks, permissions, env) |

> Повний перелік з описами Claude бачить у системному контексті щосесії; цей файл — робочий орієнтир «що коли». Оновлюй його, коли зʼявляються нові релевантні скіли.
