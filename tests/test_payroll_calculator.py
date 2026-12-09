import unittest
from decimal import Decimal

from services.payroll_calculator import PayrollCalculator, PercentagePayrollRule
from services.deduction_service import ConfiguredDeductionRule


class PayrollCalculatorTest(unittest.TestCase):
    def test_regular_overtime_and_deduction_rounding(self):
        rule = PercentagePayrollRule("5", "0", "100")
        configured = ConfiguredDeductionRule("SAMPLE", "Sample deduction", rule)
        calculator = PayrollCalculator("1.25", "8", [configured])
        employee = {"hourly_rate": "100"}
        records = [{"regular_hours": "8", "overtime_hours": "2"}]
        result = calculator.calculate_employee(employee, records)
        self.assertEqual(Decimal(result["regular_pay"]), Decimal("800.00"))
        self.assertEqual(Decimal(result["overtime_pay"]), Decimal("250.00"))
        self.assertEqual(Decimal(result["gross_pay"]), Decimal("1050.00"))
        self.assertEqual(Decimal(result["total_deductions"]), Decimal("52.50"))
        self.assertEqual(Decimal(result["net_pay"]), Decimal("997.50"))


if __name__ == "__main__":
    unittest.main()
