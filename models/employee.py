class Employee:
    def __init__(
        self,
        name,
        position,
        phone="",
        email="",
        status=True
    ):
        self.name = name
        self.position = position
        self.phone = phone
        self.email = email
        self.status = status

    def toDBCollection(self):
        return {
            'name': self.name,
            'position': self.position,
            'phone': self.phone,
            'email': self.email,
            'status': self.status
        }
