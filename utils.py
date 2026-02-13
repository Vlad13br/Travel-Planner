from typing import Optional
from sqlalchemy import asc, desc

def apply_pagination(stmt, limit: int, offset: int):
    return stmt.limit(limit).offset(offset)

def apply_sort(stmt, model, sort: Optional[str]):
    if not sort:
        return stmt

    direction = desc if sort.startswith("-") else asc
    field_name = sort.lstrip("-")

    if hasattr(model, field_name):
        return stmt.order_by(direction(getattr(model, field_name)))

    return stmt
