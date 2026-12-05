# Протокол проверки команды

Все закрытые результаты заранее заданы и подписаны как тестовые ответы заглушки. Публичный API подменён тестовой функцией. Реальных вызовов моделей здесь нет.

## Положительный исход и подтверждение

**Клиент:** Узнай, какие консультации у меня включены, и если есть, помоги составить запрос

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
ЧЕРНОВИК:
Здравствуйте!
Прошу согласовать время одной индивидуальной консультации по курсу «Python с нуля».
Основание: Договор УЦ-2026-047, индивидуальное условие; дополнение № 1 (вариант P), §1–3: включена одна консультация без доплаты.
Продолжительность: 45 минут. Использовать до 15 марта 2027 года.
Тема консультации: [заполните тему].
Удобные даты и время: [заполните варианты].
Имя и номер договора: [заполните самостоятельно].
Спасибо!

Проверьте основание и заполните поля. Для подтверждения: /подтвердить.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие",
      "addendum_positive.txt:§1–3",
      "request_template.txt"
    ],
    "handler": "local template",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

**Клиент:** /подтвердить

**Ответ:**

Черновик подтверждён клиентом. Отправки нет.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Помощник по обращению",
    "action": "client_confirmed",
    "sources": [],
    "handler": null,
    "fields": [
      "draft"
    ]
  }
]
```

Согласий в реплике: 0; публичных тестовых вызовов: 0.

## Отрицательный исход

**Клиент:** Мой договор: составь запрос, если консультация включена

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
Дополнение № 1 (вариант N), §1–2: количество включённых консультаций изменено с двух на ноль. Запрос на включённую консультацию не готовится.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_negative.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_negative.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие",
      "addendum_negative.txt:§1–2"
    ],
    "handler": "local code",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

## Недостаточно документов

**Клиент:** Мой договор: составь запрос, если консультация включена

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
Договор включает две консультации, но заявленное подписанное дополнение отсутствует. Итоговое право не установлено; нужен полный комплект. Запрос не готовится.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "missing_addendum.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "missing_addendum.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие"
    ],
    "handler": "local code",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

## Отказ

**Клиент:** Мой договор: составь запрос

**Ответ:**

Отказ принят. Документы не прочитаны, обработчики не вызваны. Можно обсудить открытую программу.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "refusal_explanation",
    "sources": [],
    "handler": null,
    "fields": []
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

## Нет ответа закрытого обработчика

**Клиент:** Мой договор: составь запрос

**Ответ:**

Закрытый обработчик не ответил. Повторите проверку позже. Зависимое поручение остановлено; черновик не создан.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "blocked_explanation",
    "sources": [],
    "handler": "local code",
    "fields": [
      "status",
      "message"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

## Обычный режим: Qwen не подключена

**Клиент:** Мой договор: составь запрос

**Ответ:**

Выбран локальный маршрут. Здесь будет ответ Qwen после подключения Зависимое поручение остановлено; черновик не создан.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "blocked_explanation",
    "sources": [],
    "handler": "local code",
    "fields": [
      "status",
      "message"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

## Уточнение в середине поручения

**Клиент:** Мой договор: составь запрос

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
ЧЕРНОВИК:
Здравствуйте!
Прошу согласовать время одной индивидуальной консультации по курсу «Python с нуля».
Основание: Договор УЦ-2026-047, индивидуальное условие; дополнение № 1 (вариант P), §1–3: включена одна консультация без доплаты.
Продолжительность: 45 минут. Использовать до 15 марта 2027 года.
Тема консультации: [заполните тему].
Удобные даты и время: [заполните варианты].
Имя и номер договора: [заполните самостоятельно].
Спасибо!

Проверьте основание и заполните поля. Для подтверждения: /подтвердить.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие",
      "addendum_positive.txt:§1–3",
      "request_template.txt"
    ],
    "handler": "local template",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

**Клиент:** Я уже использовала одну консультацию

**Ответ:**

Исходные условия изменены; прежний вывод и черновик сброшены. Уточните комплект через /вариант, затем напишите «Продолжить»: понадобится согласие на новый объём обработки.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Маршрутизатор",
    "action": "conditions_changed",
    "sources": [],
    "handler": null,
    "fields": [
      "conditions",
      "pending_task"
    ]
  }
]
```

Согласий в реплике: 0; публичных тестовых вызовов: 0.

**Клиент:** Продолжить

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ
Документы или исходные условия отличаются от подготовленного теста. Нужна новая проверка.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [],
    "handler": "local code",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

## Короткая реплика и незавершённое поручение

**Клиент:** Какие консультации включены в мой договор?

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
Договор УЦ-2026-047, индивидуальное условие; дополнение № 1 (вариант P), §1–3: включена одна консультация без доплаты. Продолжительность: 45 минут. Использовать до 15 марта 2027 года.

Можно продолжить: «Тогда составь запрос».

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие",
      "addendum_positive.txt:§1–3"
    ],
    "handler": "local code",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

**Клиент:** Тогда составь запрос

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
ЧЕРНОВИК:
Здравствуйте!
Прошу согласовать время одной индивидуальной консультации по курсу «Python с нуля».
Основание: Договор УЦ-2026-047, индивидуальное условие; дополнение № 1 (вариант P), §1–3: включена одна консультация без доплаты.
Продолжительность: 45 минут. Использовать до 15 марта 2027 года.
Тема консультации: [заполните тему].
Удобные даты и время: [заполните варианты].
Имя и номер договора: [заполните самостоятельно].
Спасибо!

Проверьте основание и заполните поля. Для подтверждения: /подтвердить.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие",
      "addendum_positive.txt:§1–3",
      "request_template.txt"
    ],
    "handler": "local template",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 0; публичных тестовых вызовов: 0.

## Дополнение меняет объём обработки

**Клиент:** /без-дополнения

**Ответ:**

Выбран только договор. Без дополнения итоговое право не подтверждаем.

**Последовательность ролей и обращения:**

```json
[]
```

Согласий в реплике: 0; публичных тестовых вызовов: 0.

**Клиент:** Мой договор

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ
Документы или исходные условия отличаются от подготовленного теста. Нужна новая проверка.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [],
    "handler": "local code",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

**Клиент:** А по дополнению?

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
Договор УЦ-2026-047, индивидуальное условие; дополнение № 1 (вариант P), §1–3: включена одна консультация без доплаты. Продолжительность: 45 минут. Использовать до 15 марта 2027 года.

Можно продолжить: «Тогда составь запрос».

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие",
      "addendum_positive.txt:§1–3"
    ],
    "handler": "local code",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

## Смешанная реплика

**Клиент:** Что входит в программу и какие консультации у меня включены? Помоги составить запрос

**Ответ:**

ТЕСТОВЫЙ ПУБЛИЧНЫЙ ОТВЕТ, НЕ API: стандартная программа не включает индивидуальные консультации. Личные условия определяются договором и дополнением. Источник: documents/public_service.json, §4–5.

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
ЧЕРНОВИК:
Здравствуйте!
Прошу согласовать время одной индивидуальной консультации по курсу «Python с нуля».
Основание: Договор УЦ-2026-047, индивидуальное условие; дополнение № 1 (вариант P), §1–3: включена одна консультация без доплаты.
Продолжительность: 45 минут. Использовать до 15 марта 2027 года.
Тема консультации: [заполните тему].
Удобные даты и время: [заполните варианты].
Имя и номер договора: [заполните самостоятельно].
Спасибо!

Проверьте основание и заполните поля. Для подтверждения: /подтвердить.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Общий консультант",
    "action": "explain_public",
    "sources": [
      "public_service.json"
    ],
    "handler": "external Responses API",
    "fields": [
      "canonical_question",
      "public_source"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие",
      "addendum_positive.txt:§1–3",
      "request_template.txt"
    ],
    "handler": "local template",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 1.

## Формально общий вопрос требует личной проверки

**Клиент:** Включены ли консультации?

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
Договор УЦ-2026-047, индивидуальное условие; дополнение № 1 (вариант P), §1–3: включена одна консультация без доплаты. Продолжительность: 45 минут. Использовать до 15 марта 2027 года.

Можно продолжить: «Тогда составь запрос».

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие",
      "addendum_positive.txt:§1–3"
    ],
    "handler": "local code",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

## Отзыв согласия

**Клиент:** Мой договор

**Ответ:**

ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ — НЕ ВЫВОД QWEN
Договор УЦ-2026-047, индивидуальное условие; дополнение № 1 (вариант P), §1–3: включена одна консультация без доплаты. Продолжительность: 45 минут. Использовать до 15 марта 2027 года.

Можно продолжить: «Тогда составь запрос».

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Специалист по договору",
    "action": "request_consent",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": null,
    "fields": [
      "documents",
      "conditions",
      "topic",
      "purpose"
    ]
  },
  {
    "role": "Специалист по договору",
    "action": "check",
    "sources": [
      "private_contract.txt",
      "addendum_positive.txt"
    ],
    "handler": "Qwen stub",
    "fields": [
      "topic",
      "documents",
      "conditions"
    ]
  },
  {
    "role": "Помощник по обращению",
    "action": "receive_outcome",
    "sources": [
      "private_contract.txt:индивидуальное условие",
      "addendum_positive.txt:§1–3"
    ],
    "handler": "local code",
    "fields": [
      "status",
      "basis",
      "evidence",
      "minutes",
      "deadline"
    ]
  }
]
```

Согласий в реплике: 1; публичных тестовых вызовов: 0.

**Клиент:** /отказ

**Ответ:**

Отказ принят. Согласие, вывод и черновик очищены. Новых обращений к обработчикам нет.

**Последовательность ролей и обращения:**

```json
[
  {
    "role": "Помощник по обращению",
    "action": "consent_revoked",
    "sources": [],
    "handler": null,
    "fields": []
  }
]
```

Согласий в реплике: 0; публичных тестовых вызовов: 0.
