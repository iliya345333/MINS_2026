from models import Order

class OrderFactory:
    _id = 1

    @classmethod
    def create(cls, customer, zone_id, items):
        order = Order(cls._id, customer, zone_id, items)
        cls._id += 1
        return order
