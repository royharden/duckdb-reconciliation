"""Synthetic acceptance and input-boundary regressions; no external data."""
from pathlib import Path
from unittest.mock import patch

import pytest

from reconcile import MAX_CENTS, MIN_CENTS, ValidationError, reconcile, report_json


def test_exact_fixture():
    assert report_json([('a', 100), ('b', 200)], [('b', 250), ('c', 300)]) == (
        Path(__file__).parent / 'fixture.json').read_text()


@pytest.mark.parametrize('rows', [[], [('a', 1)], [('x', MIN_CENTS), ('y', MAX_CENTS)]])
def test_equal(rows):
    assert reconcile(rows, rows) == {'added': [], 'removed': [], 'changed': []}


def test_one_side_empty_and_endpoints():
    rows = [('min', MIN_CENTS), ('max', MAX_CENTS)]
    assert [r['new_amount_cents'] for r in reconcile([], rows)['added']] == [MAX_CENTS, MIN_CENTS]
    assert [r['old_amount_cents'] for r in reconcile(rows, [])['removed']] == [MAX_CENTS, MIN_CENTS]


@pytest.mark.parametrize('side', ['before', 'after'])
@pytest.mark.parametrize('bad', [MIN_CENTS - 1, MAX_CENTS + 1, True, False, 1.0, '1'])
def test_invalid_amount_before_sql(side, bad):
    inputs = {'before': [], 'after': []}
    inputs[side] = [('a', bad)]
    with patch('reconcile.duckdb.connect') as connect:
        with pytest.raises(ValidationError, match=f'^{side}: amount_cents must be a signed 64-bit integer$'):
            reconcile(**inputs)
        connect.assert_not_called()


@pytest.mark.parametrize('side', ['before', 'after'])
def test_duplicate_before_sql(side):
    inputs = {'before': [], 'after': []}
    inputs[side] = [('same', 1), ('same', 2)]
    with patch('reconcile.duckdb.connect') as connect:
        with pytest.raises(ValidationError, match=f'^{side}: duplicate id$'):
            reconcile(**inputs)
        connect.assert_not_called()


@pytest.mark.parametrize('bad', [[1], [1, 2, 3], [None, 1], ['a', None], 'ab'])
def test_invalid_shape_and_id(bad):
    with patch('reconcile.duckdb.connect') as connect:
        with pytest.raises(ValidationError):
            reconcile([bad], [])
        connect.assert_not_called()


def test_quote_binding_and_sorting():
    before = [("x'); DROP TABLE old_rows; --", 2), ('', 0), ('é', -2), ('a', 1)]
    after = [("x'); DROP TABLE old_rows; --", 3), ('b', 4), ('é', MAX_CENTS)]
    expected = report_json(before, after).encode('utf-8')
    assert report_json(list(reversed(before)), list(reversed(after))).encode('utf-8') == expected
    changed = reconcile(before, after)['changed']
    assert [r['id'] for r in changed] == ["x'); DROP TABLE old_rows; --", 'é']
    assert reconcile(before, after)['removed'][0]['id'] == ''
