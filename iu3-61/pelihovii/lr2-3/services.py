
from factory import OrderFactory
from strategy import DefaultStrategy
from observer import ClientNotifier, CourierNotifier

class OrderService:
    def __init__(self, order_repo, zone_repo, courier_repo):
        self.order_repo = order_repo
        self.zone_repo = zone_repo
        self.courier_repo = courier_repo
    # def __init__(self):
        # self.order_repo = OrderRepo()      
        # self.zone_repo = ZoneRepo()        
        # self.courier_repo = CourierRepo() ломает D
        self.strategy = DefaultStrategy()
        self.observers = []
        
    
    def set_strategy(self, strategy):
        self.strategy = strategy

    def create_order(self, customer, zone_id, items):
        zone = self.zone_repo.get(zone_id)
        order = OrderFactory.create(customer, zone_id, items)
        # order = Order(self._next_id, customer, zone_id, items) ломает S
        eta = self.strategy.calculate(zone)
        order.history.append(f"ETA {eta}")
        self.order_repo.add(order)
          
        return order
    
    def add_observer(self, observer):
        self.observers.append(observer)

    def change_status(self, id, status):
        order = self.order_repo.get(id)
        order.status = status
        for obs in self.observers:
            obs.update(order)
        # if status == "cancelled":
        #     print(f"[Warehouse] Stop preparing order {order.id}")

        # if status == "delivered":
        #     print(f"[CRM] Order {order.id} completed") ломает О

        return order
        


        
        
            
