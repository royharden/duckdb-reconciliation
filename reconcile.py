"""Deterministic reconciliation of synthetic integer-cent datasets."""
import json

import duckdb

MIN_CENTS = -(2**63)
MAX_CENTS = 2**63 - 1


class ValidationError(ValueError):
    """Stable error for invalid input, raised before any SQL or connection."""


def _validate(rows, side):
    result = []
    seen = set()
    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            raise ValidationError(f'{side}: expected (id, amount_cents)')
        key, amount = row
        if not isinstance(key, str):
            raise ValidationError(f'{side}: id must be a string')
        if key in seen:
            raise ValidationError(f'{side}: duplicate id')
        if type(amount) is not int or not MIN_CENTS <= amount <= MAX_CENTS:
            raise ValidationError(f'{side}: amount_cents must be a signed 64-bit integer')
        seen.add(key)
        result.append((key, amount))
    return result


def reconcile(before, after):
    """Return added/removed/changed records, sorted by Python string ID order.

    Both inputs are fully validated before connecting. No caller SQL, files,
    extension loading, external reader, or database persistence is exposed.
    """
    before = _validate(before, 'before')
    after = _validate(after, 'after')
    with duckdb.connect(':memory:', config={
        'autoinstall_known_extensions': 'false',
        'autoload_known_extensions': 'false',
    }) as con:
        con.execute('CREATE TABLE old_rows (id VARCHAR PRIMARY KEY, amount BIGINT)')
        con.execute('CREATE TABLE new_rows (id VARCHAR PRIMARY KEY, amount BIGINT)')
        if before:
            con.executemany('INSERT INTO old_rows VALUES (?, ?)', before)
        if after:
            con.executemany('INSERT INTO new_rows VALUES (?, ?)', after)
        rows = con.execute('''
            SELECT o.id, n.id, o.amount, n.amount
            FROM old_rows o FULL OUTER JOIN new_rows n ON o.id = n.id
            WHERE o.id IS NULL OR n.id IS NULL OR o.amount <> n.amount
        ''').fetchall()
    report = {'added': [], 'removed': [], 'changed': []}
    for old_id, new_id, old, new in rows:
        kind = 'added' if old_id is None else 'removed' if new_id is None else 'changed'
        report[kind].append({'id': new_id if old_id is None else old_id,
                             'old_amount_cents': old, 'new_amount_cents': new})
    for records in report.values():
        records.sort(key=lambda record: record['id'])
    return report


def report_json(before, after):
    """Canonical UTF-8 JSON text with a trailing newline."""
    return json.dumps(reconcile(before, after), ensure_ascii=True,
                      sort_keys=True, separators=(',', ':')) + '\n'


if __name__ == '__main__':
    print(report_json([('a', 100), ('b', 200)], [('b', 250), ('c', 300)]), end='')
