from decimal import Decimal, ROUND_HALF_UP


def calculate_allocations(salary_amount_kobo: int, rules: list):
    """
    Calculate salary allocations without moving money.

    Percentage rules use the original salary amount.
    Fixed rules are all-or-nothing.
    Rules run in priority order.
    """

    if salary_amount_kobo <= 0:
        raise ValueError("Salary amount must be greater than zero")

    remaining = salary_amount_kobo
    allocations = []

    ordered_rules = sorted(
        [rule for rule in rules if rule.is_active],
        key=lambda rule: (
            rule.priority,
            rule.created_at,
            rule.id,
        ),
    )

    for rule in ordered_rules:

        if remaining <= 0:
            break

        if rule.allocation_type == "fixed":
            requested_amount = rule.value

            # Fixed allocations are all-or-nothing.
            if requested_amount > remaining:
                continue

        elif rule.allocation_type == "percentage":
            requested_amount = int(
                (
                    Decimal(salary_amount_kobo)
                    * Decimal(rule.value)
                    / Decimal(100)
                ).quantize(
                    Decimal("1"),
                    rounding=ROUND_HALF_UP,
                )
            )

            # Never allocate more than the remaining salary.
            requested_amount = min(requested_amount, remaining)

        else:
            raise ValueError("Invalid allocation type")

        if requested_amount <= 0:
            continue

        allocations.append({
            "rule_id": rule.id,
            "rule_name": rule.name,
            "wallet_id": rule.wallet_id,
            "beneficiary_id": rule.beneficiary_id,
            "amount_kobo": requested_amount,
            "priority": rule.priority,
        })

        remaining -= requested_amount

    return {
        "salary_amount_kobo": salary_amount_kobo,
        "allocated_amount_kobo": salary_amount_kobo - remaining,
        "remaining_amount_kobo": remaining,
        "allocations": allocations,
    }