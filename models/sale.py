from bson.decimal128 import Decimal128
from datetime import datetime, timezone

class Sale:
    def __init__(
        self,
        employee_id,
        items,
        total,
        customer_id=None,
        status="COMPLETED",
        employee_name=None,
        customer_name=None
    ):
        self.employee_id = employee_id
        self.employee_name = employee_name
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.items = items
        self.total = total
        self.status = status
        self.date = datetime.now(timezone.utc)

    def toDBCollection(self):
        sale_items = []

        for item in self.items:
            sale_items.append({
                'product_id': item['product_id'],
                'product_name': item['product_name'],
                'quantity': item['quantity'],
                'unit_price': Decimal128(
                    str(item['unit_price'])
                ),
                'subtotal': Decimal128(
                    str(item['subtotal'])
                )
            })

        return {
            'employee_id': self.employee_id,
            'employee_name': self.employee_name,
            'customer_id': self.customer_id,
            'customer_name': self.customer_name,
            'items': sale_items,
            'total': Decimal128(str(self.total)),
            'date': self.date,
            'status': self.status
        }
