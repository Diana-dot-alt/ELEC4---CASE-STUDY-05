def build_payslip_snapshot(payroll_item, employee, period, deductions):
    return {
        "organization": "Pangasinan State University - Part-Time Payroll",
        "employee_number": employee["employee_number"],
        "employee_name": employee["full_name"],
        "department": employee["department"],
        "period": period["name"],
        "regular_hours": payroll_item["regular_hours"],
        "overtime_hours": payroll_item["overtime_hours"],
        "hourly_rate": payroll_item["hourly_rate"],
        "regular_pay": payroll_item["regular_pay"],
        "overtime_pay": payroll_item["overtime_pay"],
        "other_earnings": payroll_item["other_earnings"],
        "deductions": deductions,
        "total_deductions": payroll_item["total_deductions"],
        "gross_pay": payroll_item["gross_pay"],
        "net_pay": payroll_item["net_pay"],
    }
