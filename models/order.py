"""HU-11: pedido operativo; no representa una venta ni descuenta stock."""
from datetime import datetime, timezone
from bson.decimal128 import Decimal128


class Order:
    def __init__(self, employee_id, employee_name, customer_id, customer_name, items, total, notes=''):
        self.employee_id = employee_id
        self.employee_name = employee_name
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.items = items
        self.total = total
        self.notes = notes
        self.created_at = datetime.now(timezone.utc)

    def toDBCollection(self):
        return {
            'employee_id': self.employee_id,
            'employee_name': self.employee_name,
            'customer_id': self.customer_id,
            'customer_name': self.customer_name,
            'items': [{
                'product_id': item['product_id'],
                'product_name': item['product_name'],
                'quantity': item['quantity'],
                'unit_price': Decimal128(str(item['unit_price'])),
                'subtotal': Decimal128(str(item['subtotal'])),
            } for item in self.items],
            'total': Decimal128(str(self.total)),
            'notes': self.notes,
            'status': 'PENDING',
            'created_at': self.created_at,
            'updated_at': self.created_at,
        }
