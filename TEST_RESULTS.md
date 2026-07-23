# PromptShield Backend Test Results

## Execution Summary
- Command run: `.venv\Scripts\python.exe -m pytest -q`
- Location: `backend`
- Interpreter: `backend\.venv\Scripts\python.exe`
- Result: `100 passed`
- Total runtime: `10.13s`
- Warnings: `1 warning`

## Detailed Result
```
........................................................................ [ 72%]
............................                                             [100%]
============================== warnings summary ===============================
.venv\Lib\site-packages\reportlab\lib\rl_safe_eval.py:12
  C:\Users\harsh\OneDrive\Desktop\promptshield-fixed\promptshield\backend\.venv\Lib\site-packages\reportlab\lib\rl_safe_eval.py:12: DeprecationWarning: ast.NameConstant is deprecated and will be removed in Python 3.14; use ast.Constant instead
    haveNameConstant = hasattr(ast,'NameConstant')

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
100 passed, 1 warning in 10.13s
```

## Notes
- The backend test suite executed successfully from the project virtual environment.
- The warning originates from `reportlab` and does not fail the suite.
- No auth-related tests were present because authentication features have been removed from the current app.
