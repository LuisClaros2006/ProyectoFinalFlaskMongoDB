class Customer:
    def __init__(
        self,
        name,
        phone="",
        email="",
        status=True
    ):
        self.name = name
        self.phone = phone
        self.email = email
        self.status = status

    def toDBCollection(self):
        return {
            'name': self.name,
            'phone': self.phone,
            'email': self.email,
            'status': self.status
        }