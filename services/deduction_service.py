from decimal import Decimal


class ConfiguredDeductionRule:
    def __init__(self, code, name, rule):
        self.code = code
        self.name = name
        self.rule = rule

    def calculate(self, base, gross=None):
        return self.rule.calculate(base, gross)
