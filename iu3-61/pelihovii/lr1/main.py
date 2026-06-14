from repositories import CourierRepository, IncrementalIdGenerator, OrderRepository, ZoneRepository
from services import (
    CourierService,
    DefaultDeliveryTimeCalculator,
    OrderService,
    ReportingService,
    StatusTransitionPolicy,
    ZoneService,
)
from ui import ConsoleApp


def seed_data(zone_service: ZoneService, courier_service: CourierService, order_service: OrderService) -> None:
    center = zone_service.create_zone("Центр", 25)
    suburb = zone_service.create_zone("Пригород", 45)

    courier_service.create_courier("Иван", "велосипед")
    courier_service.create_courier("Олег", "скутер")

    order_service.create_order("Анна", "ул. Ленина, 10", center.id, ["Пицца", "Сок"])
    order_service.create_order("Петр", "ул. Гагарина, 7", suburb.id, ["Суши"])



def build_app() -> ConsoleApp:
    zone_repository = ZoneRepository()
    courier_repository = CourierRepository()
    order_repository = OrderRepository()

    zone_service = ZoneService(zone_repository, IncrementalIdGenerator())
    courier_service = CourierService(courier_repository, IncrementalIdGenerator())
    order_service = OrderService(
        order_repository=order_repository,
        courier_service=courier_service,
        zone_service=zone_service,
        time_calculator=DefaultDeliveryTimeCalculator(),
        status_policy=StatusTransitionPolicy(),
        id_generator=IncrementalIdGenerator(),
    )
    reporting_service = ReportingService(order_service, courier_service, zone_service)

    app = ConsoleApp(zone_service, courier_service, order_service, reporting_service)
    seed_data(zone_service, courier_service, order_service)
    return app


if __name__ == "__main__":
    build_app().run()
