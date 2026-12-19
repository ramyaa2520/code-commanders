from decimal import Decimal


def calculate_savings(current_cost, optimized_cost):
    return max(Decimal(0), current_cost - optimized_cost).quantize(Decimal("0.01"))


def estimate(issue, base):
    # Simulation only. Leave variable charges and separately billed storage untouched.
    fraction = {"idle": "1", "oversized": "0.5", "unused_storage": "1"}.get(issue, "0")
    return calculate_savings(base, base * (1 - Decimal(fraction)))
