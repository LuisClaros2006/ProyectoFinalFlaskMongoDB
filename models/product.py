
from bson.decimal128 import Decimal128

class Product:
    def __init__(
        self,
        name,
        description,
        category_id,
        price,
        stock,
        status=True,
        image_url="",
        min_stock=5
    ):
        self.name = name
        self.description = description
        self.category_id = category_id
        self.price = Decimal128(str(price))
        self.stock = stock
        self.status = status
        self.image_url = image_url
        self.min_stock = min_stock

    def toDBCollection(self):
        return {
            'name': self.name,
            'description': self.description,
            'category_id': self.category_id,
            'price': self.price,
            'stock': self.stock,
            'status': self.status,
            'image_url': self.image_url,
            'min_stock': self.min_stock
        }
