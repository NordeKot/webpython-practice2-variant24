# ER-схема · рисунок 24, стр. 87

```mermaid
erDiagram
    direction LR
    ENTITY |o--o{ ASSIGNMENT : "entity → identifier"
    ASSIGNMENT |o--o{ FEEDBACK : "assignment → identifier"
    ENTITY {
        int identifier PK
        int created
        str ip
        str locale
        str platform
    }
    ASSIGNMENT {
        int identifier PK
        int created
        str parameter
        int entity FK
        str tags
        str stage
        int triggered
    }
    FEEDBACK {
        int identifier PK
        int created
        str output
        str stage
        str exception
        int assignment FK
        int cache_hit
        int duration
    }
```

`Entity` описывает посетителя. `Assignment` хранит его задачу.
`Feedback` хранит результат вычисления. Колонки и типы перенесены из рисунка 24.
В SQLite `identifier` — первичный ключ каждой таблицы. Внешние ключи
`Assignment.entity` и `Feedback.assignment` обязательны в реализации по отметкам у полей на рисунке 24.
На рисунке у связи со стороны родителя также стоит кружок (0..1).
Приложение требует существующего родителя, чтобы каждый запуск принадлежал
посетителю, а каждый результат — задаче.
У одного родителя допускается ноль или несколько дочерних строк.
API создаёт один результат на запуск, а схема базы и отчёт поддерживают
несколько результатов на одну задачу.

В версии WebM → WebP поле Assignment.parameter содержит WebM в Base64,
а Feedback.output содержит миниатюру WebP в Base64. Очередь использует
Assignment.stage и Assignment.triggered из той же ER-схемы.

## Формула (24)

```sql
SELECT DISTINCT a.parameter, f.cache_hit, f.output
FROM assignment AS a
LEFT JOIN feedback AS f
    ON a.identifier = f.assignment
   AND f.created > :cutoff
```

`cutoff = now - 300` секунд. Отбор результатов встроен в условие соединения,
поэтому при отсутствии свежего Feedback задача остаётся в отчёте с двумя
`NULL` справа. Результату возрастом ровно пять минут соответствует `NULL`.
`DISTINCT` оставляет одну строку для каждой уникальной тройки. Отчёт является
запросом и отдельная таблица для него в ER-схеме не нужна.
