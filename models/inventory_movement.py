from datetime import datetime, timezone


class InventoryMovement:
    def __init__(self, product_id, product_name, movement_type, quantity,
                 previous_stock, resulting_stock, reason):
        self.product_id = product_id
        self.product_name = product_name
        self.movement_type = movement_type
        self.quantity = quantity
        self.previous_stock = previous_stock
        self.resulting_stock = resulting_stock
        self.reason = reason
        self.date = datetime.now(timezone.utc)

    def toDBCollection(self):
        return {
            'product_id': self.product_id,
            'product_name': self.product_name,
            'movement_type': self.movement_type,
            'quantity': self.quantity,
            'previous_stock': self.previous_stock,
            'resulting_stock': self.resulting_stock,
            'reason': self.reason,
            'date': self.date,
        }
