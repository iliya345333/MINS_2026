
from repositories import ZoneRepo, CourierRepo, OrderRepo
from models import DeliveryZone, Courier
from services import OrderService
from strategy import FastStrategy
from observer import ClientNotifier, CourierNotifier


zone_repo = ZoneRepo()
courier_repo = CourierRepo()
order_repo = OrderRepo()

zone_repo.add(DeliveryZone(1, "Center", 30))
courier_repo.add(Courier(1, "Ivan"))



service = OrderService(order_repo, zone_repo, courier_repo)
# service = OrderService() ломает D
service.add_observer(ClientNotifier())
service.add_observer(CourierNotifier())
# service = OrderService(order_repo, zone_repo, courier_repo) ломает О

order = service.create_order("Alex", 1, ["Pizza"])
service.change_status(order.id, "assigned")

service.set_strategy(FastStrategy())
order2 = service.create_order("Bob", 1, ["Sushi"])
