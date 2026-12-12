#!/usr/bin/env python3
"""Pessimistic cash model. Missing inputs stay null. Never invents a price."""

import argparse
import json
import sys
from decimal import Decimal, ROUND_HALF_UP

Q = Decimal("0.01")
SHAPE = {
    "currency": "RUB",
    "price": None,
    "variable_cost": None,
    "fixed_monthly": None,
    "leads_monthly": None,
    "close_rate": None,
    "refund_rate": None,
    "cash_delay_days": None,
    "tax_rate": None,
    "cash_on_hand": None,
}


def money(value):
    if value is None:
        return None
    return format(value.quantize(Q, rounding=ROUND_HALF_UP), "f")


def num(raw, name, low=None, high=None):
    if raw is None or raw == "":
        return None
    try:
        value = Decimal(str(raw))
    except Exception:
        raise SystemExit("bad number: " + name)
    if low is not None and value < low:
        raise SystemExit(name + " below " + str(low))
    if high is not None and value > high:
        raise SystemExit(name + " above " + str(high))
    return value


def ratio(part, whole):
    if part is None or whole in (None, Decimal("0")):
        return None
    return money(part / whole)


def build(raw):
    price = num(raw.get("price"), "price", Decimal("0"))
    variable = num(raw.get("variable_cost"), "variable_cost", Decimal("0"))
    fixed = num(raw.get("fixed_monthly"), "fixed_monthly", Decimal("0"))
    leads = num(raw.get("leads_monthly"), "leads_monthly", Decimal("0"))
    close = num(raw.get("close_rate"), "close_rate", Decimal("0"), Decimal("1"))
    refund = num(raw.get("refund_rate"), "refund_rate", Decimal("0"), Decimal("1"))
    delay = num(raw.get("cash_delay_days"), "cash_delay_days", Decimal("0"))
    tax = num(raw.get("tax_rate"), "tax_rate", Decimal("0"), Decimal("1"))
    cash = num(raw.get("cash_on_hand"), "cash_on_hand")

    sales = leads * close if leads is not None and close is not None else None
    collected = None
    variable_spend = None
    unit_after_refund = None
    if price is not None and refund is not None:
        collected_unit = price * (Decimal("1") - refund)
        if variable is not None:
            unit_after_refund = collected_unit - variable
        if sales is not None:
            collected = sales * collected_unit
    if sales is not None and variable is not None:
        variable_spend = sales * variable

    contribution = None
    if collected is not None and variable_spend is not None:
        contribution = collected - variable_spend

    operating = None
    if contribution is not None and fixed is not None:
        operating = contribution - fixed

    tax_amount = None
    after_tax = None
    if operating is not None and tax is not None:
        tax_amount = operating * tax if operating > 0 else Decimal("0")
        after_tax = operating - tax_amount

    break_even = None
    if fixed is not None and unit_after_refund is not None and unit_after_refund > 0:
        break_even = fixed / unit_after_refund

    runway = None
    if cash is not None and operating is not None and operating < 0:
        runway = cash / (-operating)

    return {
        "currency": raw.get("currency") or None,
        "inputs": {
            "price": money(price),
            "variable_cost": money(variable),
            "fixed_monthly": money(fixed),
            "leads_monthly": money(leads),
            "close_rate": money(close) if close is not None else None,
            "refund_rate": money(refund) if refund is not None else None,
            "cash_delay_days": money(delay),
            "tax_rate": money(tax) if tax is not None else None,
            "cash_on_hand": money(cash),
        },
        "sales_monthly": money(sales),
        "collected_monthly": money(collected),
        "variable_spend_monthly": money(variable_spend),
        "contribution_monthly": money(contribution),
        "operating_monthly": money(operating),
        "tax_monthly": money(tax_amount),
        "after_tax_monthly": money(after_tax),
        "unit_left_after_refund_and_cost": money(unit_after_refund),
        "break_even_sales": money(break_even),
        "contribution_margin_on_collected": ratio(contribution, collected),
        "runway_months_if_loss": money(runway),
        "assumptions": [
            "Variable cost is spent on every closed sale, including later refunds.",
            "A refund returns the price and does not return the variable cost.",
            "Tax applies only to a positive operating result and only when tax_rate is set.",
            "Null means the input was missing. Zero means the user said zero.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Pessimistic monthly cash model")
    parser.add_argument("path", nargs="?", help="JSON inputs. Reads stdin when omitted.")
    parser.add_argument("--shape", action="store_true", help="Print an empty input and exit.")
    args = parser.parse_args()
    if args.shape:
        json.dump(SHAPE, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return
    if args.path:
        with open(args.path, encoding="utf-8") as handle:
            raw = json.load(handle)
    else:
        raw = json.load(sys.stdin)
    json.dump(build(raw), sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
