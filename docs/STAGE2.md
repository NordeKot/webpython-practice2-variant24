# Этап 2. Покрытие ветвей

Команда: python -m coverage run --branch --source=practice24 -m pytest -q

4 passed. Тесты Hypothesis работают через HTTP с моделью в памяти.

```text
Name                           Stmts   Miss Branch BrPart  Cover   Missing
--------------------------------------------------------------------------
src\practice24\__init__.py         0      0      0      0   100%
src\practice24\client.py          72      0      4      0   100%
src\practice24\compute.py         15     15      2      0     0%   3-23
src\practice24\coursework.py      10     10      4      0     0%   3-15
src\practice24\memory.py          48      0     14      0   100%
src\practice24\model.py           44      0      0      0   100%
src\practice24\routes.py          76      0     10      0   100%
src\practice24\runner.py          26      4      4      0    87%   28-31
src\practice24\schema.py          12      0      2      0   100%
src\practice24\web.py             61      7     10      1    89%   82-87, 91
src\practice24\xmlio.py           36      0     10      0   100%
--------------------------------------------------------------------------
TOTAL                            400     36     60      1    91%
```
