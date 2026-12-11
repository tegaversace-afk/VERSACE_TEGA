from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from backend.app.services.split_engine import calculate_allocations


def make_rule(
    rule_id,
    name,
    allocation_type,
    value,
    priority,
    is_active=True,
):
    return SimpleNamespace(
        id=rule_id,
        name=name,
        allocation_type=allocation_type,
        value=value,
        priority=priority,
        is_active=is_active,
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        wallet_id=rule_id if allocation_type == "percentage" else None,
        beneficiary_id=rule_id if allocation_type == "fixed" else None,
    )


def test_percentage_allocation():
    rules = [
        make_rule(1, "Savings", "percentage", 20, 1)
    ]

    result = calculate_allocations(60_000_000, rules)

    assert result["allocated_amount_kobo"] == 12_000_000
    assert result["remaining_amount_kobo"] == 48_000_000


def test_fixed_allocation():
    rules = [
        make_rule(1, "Family Support", "fixed", 5_000_000, 1)
    ]

    result = calculate_allocations(60_000_000, rules)

    assert result["allocated_amount_kobo"] == 5_000_000
    assert result["remaining_amount_kobo"] == 55_000_000


def test_priority_order():
    rules = [
        make_rule(2, "Second", "fixed", 10_000_000, 2),
        make_rule(1, "First", "fixed", 5_000_000, 1),
    ]

    result = calculate_allocations(60_000_000, rules)

    assert result["allocations"][0]["rule_name"] == "First"
    assert result["allocations"][1]["rule_name"] == "Second"


def test_fixed_rule_is_skipped_if_insufficient_balance():
    rules = [
        make_rule(1, "Large Transfer", "fixed", 70_000_000, 1),
        make_rule(2, "Small Transfer", "fixed", 5_000_000, 2),
    ]

    result = calculate_allocations(60_000_000, rules)

    assert result["allocated_amount_kobo"] == 5_000_000
    assert result["remaining_amount_kobo"] == 55_000_000


def test_allocations_never_exceed_salary():
    rules = [
        make_rule(1, "Savings", "percentage", 80, 1),
        make_rule(2, "Family", "fixed", 20_000_000, 2),
    ]

    result = calculate_allocations(60_000_000, rules)

    assert result["allocated_amount_kobo"] <= 60_000_000
    assert result["remaining_amount_kobo"] >= 0


def test_inactive_rules_are_ignored():
    rules = [
        make_rule(1, "Inactive Savings", "fixed", 10_000_000, 1, False)
    ]

    result = calculate_allocations(60_000_000, rules)

    assert result["allocated_amount_kobo"] == 0
    assert result["remaining_amount_kobo"] == 60_000_000


def test_zero_salary_is_rejected():
    with pytest.raises(ValueError):
        calculate_allocations(0, [])


def test_invalid_allocation_type_is_rejected():
    rules = [
        make_rule(1, "Invalid Rule", "unknown", 10_000_000, 1)
    ]

    with pytest.raises(ValueError):
        calculate_allocations(60_000_000, rules)
