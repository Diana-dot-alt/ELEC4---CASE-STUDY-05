from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Employee:
    id: int
    employee_number: str
    full_name: str
    email: str
    department: str
    position: str
    hourly_rate: Decimal
    status: str = "Active"

    def to_dict(self):
        return {
            "id": self.id,
            "number": self.employee_number,
            "name": self.full_name,
            "email": self.email,
            "department": self.department,
            "role": self.position,
            "rate": format(self.hourly_rate, ".2f"),
            "status": self.status,
        }
