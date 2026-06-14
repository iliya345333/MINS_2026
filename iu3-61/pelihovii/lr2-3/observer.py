
class Observer:
    def update(self, order):
        pass

class ClientNotifier(Observer):
    def update(self, order):
        print(f"[Client] Order {order.id} status: {order.status}")

class CourierNotifier(Observer):
    def update(self, order):
        if order.courier_id:
            print(f"[Courier] Order {order.id} assigned to you")
# class WarehouseNotifier(Observer):
#     def update(self, order):
#         print("Warehouse notified")