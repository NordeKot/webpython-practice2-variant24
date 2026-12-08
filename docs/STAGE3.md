# Этап 3. Покрытие ветвей с SQLite

На Python 3.12 под Windows выполнено:

```sh
python -m coverage run --branch --source=practice24 -m pytest -q
python -m coverage report -m
```

**Результат — 6 passed за 13,12 с.** Тесты с Hypothesis проверили все 11
обработчиков через HTTP, Basic Auth, XML, реальный запуск subprocess,
повторное открытие SQLite и границу отчёта. В `routes.py` выполнены
76 из 76 операторов и 10 из 10 переходов. Для всех модулей выполнены
404 из 441 оператора и 44 из 52 переходов (84,6% переходов).
В CLI-процессе coverage отдельно не собирался, его вывод проверен через HTTP
и на пяти входных файлах.

```text
Name                         Stmts  Miss  Branch  BrPart  Cover
practice24/__init__.py           0     0       0       0   100%
practice24/client.py            72     0       4       0   100%
practice24/compute.py           15    15       2       0     0%
practice24/coursework.py        10    10       4       0     0%
practice24/model.py             44     0       0       0   100%
practice24/orm.py               29     0       0       0   100%
practice24/routes.py            76     0      10       0   100%
practice24/runner.py            26     4       4       0    87%
practice24/schema.py            11     0       2       0   100%
practice24/storage.py           59     1       6       1    97%
practice24/web.py               63     7      10       1    89%
practice24/xmlio.py             36     0      10       0   100%
TOTAL                          441    37      52       2    91%
```
