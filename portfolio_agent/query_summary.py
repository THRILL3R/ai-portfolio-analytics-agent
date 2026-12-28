"""
Describe a SELECT in plain words, from its syntax tree.

This lets a reader check what was actually queried (which filters, grouping and ordering) without reading SQL.
It is derived only from the statement and its bound values, so it cannot claim something the query did not do.
Anything that cannot be described yields None rather than a guess.
"""

from __future__ import annotations

from typing import Any, Optional, Sequence

# SQLGlot is imported inside the functions: without it the app must still start (and refuse every query).
_AGGREGATES = {"Sum": "Total of", "Avg": "Average of", "Min": "Lowest", "Max": "Highest", "Count": "Number of"}


def _plain(node) -> str:
    """SQL text without table aliases, which mean nothing to the reader."""
    from sqlglot import exp

    copy = node.copy()
    for column in copy.find_all(exp.Column):
        column.set("table", None)
    return copy.sql(dialect="sqlite")


def _selected(item) -> str:
    from sqlglot import exp

    inner = item.unalias()
    for name, words in _AGGREGATES.items():
        kind = getattr(exp, name)
        found = inner if isinstance(inner, kind) else inner.find(kind)
        if found is not None:
            target = found.this
            if isinstance(found, exp.Count):
                if isinstance(target, exp.Star):
                    return f"{words} rows"
                if isinstance(target, exp.Distinct):
                    return f"{words} different {', '.join(_plain(e) for e in target.expressions)}"
            return f"{words} {_plain(target)}"
    if isinstance(inner, exp.Star):
        return "All columns"
    return item.alias if item.alias and not isinstance(inner, exp.Column) else _plain(inner)


def _bind(sql: str, values: list) -> str:
    """Write each value where its ``?`` stands in the text (for display only; never executed)."""
    import sqlglot
    from sqlglot import exp
    from sqlglot.tokens import TokenType

    marks = [t for t in sqlglot.tokenize(sql, read="sqlite") if t.token_type == TokenType.PLACEHOLDER]
    if len(marks) != len(values):
        raise ValueError("placeholder count does not match")
    for token, value in reversed(list(zip(marks, values))):
        sql = sql[: token.start] + exp.convert(value).sql(dialect="sqlite") + sql[token.end + 1:]
    return sql


def summarise_sql(sql: Optional[str], params: Optional[Sequence[Any]] = None) -> Optional[str]:
    try:
        import sqlglot
        from sqlglot import exp

        tree = sqlglot.parse_one(_bind(sql, list(params or [])), dialect="sqlite")
        if not isinstance(tree, exp.Select):
            return None
        ctes = {cte.alias for cte in tree.find_all(exp.CTE)}
        tables = list(dict.fromkeys(t.name for t in tree.find_all(exp.Table) if t.name not in ctes))
        columns = [_selected(item) for item in tree.expressions]
        parts = [", ".join(columns[:4]) + (" and more" if len(columns) > 4 else "")]
        parts[0] = parts[0][0].upper() + parts[0][1:]
        if tables:
            parts.append("from " + ", ".join(tables))
        where = tree.args.get("where")
        if where:
            parts.append("only where " + _plain(where.this))
        group = tree.args.get("group")
        if group:
            parts.append("per " + ", ".join(_plain(e) for e in group.expressions))
        having = tree.args.get("having")
        if having:
            parts.append("keeping groups where " + _plain(having.this))
        order = tree.args.get("order")
        if order:
            parts.append("sorted by " + ", ".join(
                f"{_plain(o.this)} ({'highest' if o.args.get('desc') else 'lowest'} first)" for o in order.expressions))
        limit = tree.args.get("limit")
        if limit:
            parts.append(f"first {_plain(limit.expression)}")
        return "; ".join(parts)
    except Exception:
        return None
