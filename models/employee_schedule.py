"""HU-10: horario semanal asociado a un empleado."""
from datetime import datetime, timezone


class EmployeeSchedule:
    def __init__(self, employee_id, employee_name, weekday, start_time, end_time):
        self.employee_id = employee_id
        self.employee_name = employee_name
        self.weekday = weekday
        self.start_time = start_time
        self.end_time = end_time
        self.created_at = datetime.now(timezone.utc)

    def toDBCollection(self):
        return {
            'employee_id': self.employee_id,
            'employee_name': self.employee_name,
            'weekday': self.weekday,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'created_at': self.created_at,
        }
