from decimal import Decimal, ROUND_HALF_UP


MONEY = Decimal("0.01")


class PayrollRule:
    def calculate(self, base, gross=None):
        raise NotImplementedError


class PercentagePayrollRule(PayrollRule):
    def __init__(self, value, threshold="0", cap=None):
        self.value = Decimal(str(value))
        self.threshold = Decimal(str(threshold))
        self.cap = Decimal(str(cap)) if cap is not None else None

    def calculate(self, base, gross=None):
        if base <= self.threshold:
            return Decimal("0").quantize(MONEY)
        amount = base * self.value / Decimal("100")
        if self.cap is not None:
            amount = min(amount, self.cap)
        return amount.quantize(MONEY, rounding=ROUND_HALF_UP)


class FixedPayrollRule(PayrollRule):
    def __init__(self, value, threshold="0", cap=None):
        self.value = Decimal(str(value))
        self.threshold = Decimal(str(threshold))
        self.cap = Decimal(str(cap)) if cap is not None else None

    def calculate(self, base, gross=None):
        if base <= self.threshold:
            return Decimal("0").quantize(MONEY)
        amount = self.value
        if self.cap is not None:
            amount = min(amount, self.cap)
        return amount.quantize(MONEY, rounding=ROUND_HALF_UP)


class PayrollCalculator:
    def __init__(self, overtime_multiplier, overtime_threshold=8, deduction_rules=None):
        self.overtime_multiplier = Decimal(str(overtime_multiplier))
        self.overtime_threshold = Decimal(str(overtime_threshold))
        self.deduction_rules = deduction_rules or []

    def calculate_employee(self, employee, time_records):
        regular_hours = sum((Decimal(str(r["regular_hours"])) for r in time_records), Decimal("0"))
        overtime_hours = sum((Decimal(str(r["overtime_hours"])) for r in time_records), Decimal("0"))
        hourly_rate = Decimal(str(employee["hourly_rate"]))
        regular_pay = (regular_hours * hourly_rate).quantize(MONEY, rounding=ROUND_HALF_UP)
        overtime_pay = (overtime_hours * hourly_rate * self.overtime_multiplier).quantize(
            MONEY, rounding=ROUND_HALF_UP
        )
        other_earnings = Decimal("0")
        gross = (regular_pay + overtime_pay + other_earnings).quantize(MONEY, rounding=ROUND_HALF_UP)

        deductions = []
        for rule in self.deduction_rules:
            amount = rule.calculate(gross, gross)
            deductions.append({"code": rule.code, "name": rule.name, "amount": amount})
        total_deductions = sum((d["amount"] for d in deductions), Decimal("0")).quantize(MONEY)
        net = (gross - total_deductions).quantize(MONEY, rounding=ROUND_HALF_UP)
        return {
            "regular_hours": str(regular_hours.quantize(Decimal("0.01"))),
            "overtime_hours": str(overtime_hours.quantize(Decimal("0.01"))),
            "hourly_rate": str(hourly_rate.quantize(MONEY)),
            "regular_pay": str(regular_pay),
            "overtime_pay": str(overtime_pay),
            "other_earnings": str(other_earnings),
            "gross_pay": str(gross),
            "deductions": [{"code": d["code"], "name": d["name"], "amount": str(d["amount"])} for d in deductions],
            "total_deductions": str(total_deductions),
            "net_pay": str(net),
        }
