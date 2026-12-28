# stockroom

Reports on what's in the stockroom.

```python
from stockroom.reports import low_stock

low_stock(items, minimum=5)
```

## Development

CI runs these on every change:

```sh
ruff check .
ruff format --check .
mypy .
pytest
```
