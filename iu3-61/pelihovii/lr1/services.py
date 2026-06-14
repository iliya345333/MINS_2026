from __future__ import annotations

from typing import Iterable, List, Protocol

from exceptions import BusinessRuleError, InvalidStatusTransitionError
from models import Courier, CourierStatus, DeliveryZone, Order, OrderStatus
from repositories import CourierRepository, IdGenerator, OrderRepository, ZoneRepository


class DeliveryTimeCalculator(Protocol):
    def calculate_for_zone(self, zone: DeliveryZone) -> int:
        ...


class DefaultDeliveryTimeCalculator:
    def calculate_for_zone(self, zone: DeliveryZone) -> int:
        return zone.estimated_minutes


class StatusTransitionPolicy:
    _allowed_transitions = {
        OrderStatus.CREATED: {OrderStatus.ASSIGNED, OrderStatus.COOKING, OrderStatus.CANCELLED},
        OrderStatus.ASSIGNED: {OrderStatus.COOKING, OrderStatus.ON_THE_WAY, OrderStatus.CANCELLED},
        OrderStatus.COOKING: {OrderStatus.ON_THE_WAY, OrderStatus.CANCELLED},
        OrderStatus.ON_THE_WAY: {OrderStatus.DELIVERED},
        OrderStatus.DELIVERED: set(),
        OrderStatus.CANCELLED: set(),
    }

    def ensure_allowed(self, current_status: OrderStatus, new_status: OrderStatus) -> None:
        if current_status == new_status:
            return
        allowed = self._allowed_transitions[current_status]
        if new_status not in allowed:
            raise InvalidStatusTransitionError(
                f"Нельзя перевести заказ из статуса '{current_status.value}' в '{new_status.value}'"
            )


class ZoneService:
    def __init__(self, zone_repository: ZoneRepository, id_generator: IdGenerator) -> None:
        self._zone_repository = zone_repository
        self._id_generator = id_generator

    def create_zone(self, name: str, estimated_minutes: int) -> DeliveryZone:
        zone = DeliveryZone(
            id=self._id_generator.next_id(),
            name=name,
            estimated_minutes=estimated_minutes,
        )
        return self._zone_repository.add(zone)

    def delete_zone(self, zone_id: int, orders: Iterable[Order]) -> None:
        if any(order.zone_id == zone_id for order in orders):
            raise BusinessRuleError("Нельзя удалить зону, которая используется в заказах")
        self._zone_repository.remove(zone_id)

    def get_zone(self, zone_id: int) -> DeliveryZone:
        return self._zone_repository.get_by_id(zone_id)

    def list_zones(self) -> List[DeliveryZone]:
        return self._zone_repository.list_all()


class CourierService:
    def __init__(self, courier_repository: CourierRepository, id_generator: IdGenerator) -> None:
        self._courier_repository = courier_repository
        self._id_generator = id_generator

    def create_courier(self, name: str, transport: str) -> Courier:
        courier = Courier(
            id=self._id_generator.next_id(),
            name=name,
            transport=transport,
        )
        return self._courier_repository.add(courier)

    def delete_courier(self, courier_id: int, orders: Iterable[Order]) -> None:
        active_statuses = {OrderStatus.ASSIGNED, OrderStatus.COOKING, OrderStatus.ON_THE_WAY}
        if any(order.courier_id == courier_id and order.status in active_statuses for order in orders):
            raise BusinessRuleError("Нельзя удалить курьера, назначенного на активный заказ")
        self._courier_repository.remove(courier_id)

    def set_status(self, courier_id: int, new_status: CourierStatus) -> Courier:
        courier = self._courier_repository.get_by_id(courier_id)
        courier.status = new_status
        return courier

    def get_courier(self, courier_id: int) -> Courier:
        return self._courier_repository.get_by_id(courier_id)

    def list_couriers(self) -> List[Courier]:
        return self._courier_repository.list_all()

    def ensure_available(self, courier_id: int) -> Courier:
        courier = self.get_courier(courier_id)
        if courier.status != CourierStatus.AVAILABLE:
            raise BusinessRuleError("Курьер недоступен для назначения")
        return courier


class OrderService:
    def __init__(
        self,
        order_repository: OrderRepository,
        courier_service: CourierService,
        zone_service: ZoneService,
        time_calculator: DeliveryTimeCalculator,
        status_policy: StatusTransitionPolicy,
        id_generator: IdGenerator,
    ) -> None:
        self._order_repository = order_repository
        self._courier_service = courier_service
        self._zone_service = zone_service
        self._time_calculator = time_calculator
        self._status_policy = status_policy
        self._id_generator = id_generator

    def create_order(self, customer_name: str, address: str, zone_id: int, items: List[str]) -> Order:
        zone = self._zone_service.get_zone(zone_id)
        estimated = self._time_calculator.calculate_for_zone(zone)
        order = Order(
            id=self._id_generator.next_id(),
            customer_name=customer_name,
            address=address,
            zone_id=zone_id,
            items=items,
            estimated_delivery_minutes=estimated,
        )
        order.history.append(f"Заказ создан. Оценочное время доставки: {estimated} мин.")
        return self._order_repository.add(order)

    def assign_courier(self, order_id: int, courier_id: int) -> Order:
        order = self._order_repository.get_by_id(order_id)
        if order.status in {OrderStatus.DELIVERED, OrderStatus.CANCELLED}:
            raise BusinessRuleError("Нельзя назначить курьера на завершенный или отмененный заказ")
        if order.courier_id is not None:
            raise BusinessRuleError("К этому заказу уже назначен курьер")

        courier = self._courier_service.ensure_available(courier_id)
        order.courier_id = courier.id
        order.status = OrderStatus.ASSIGNED
        order.history.append(f"Назначен курьер #{courier.id} ({courier.name})")
        self._courier_service.set_status(courier_id, CourierStatus.BUSY)
        return order

    def change_status(self, order_id: int, new_status: OrderStatus) -> Order:
        order = self._order_repository.get_by_id(order_id)
        self._status_policy.ensure_allowed(order.status, new_status)

        if new_status == OrderStatus.ON_THE_WAY and order.courier_id is None:
            raise BusinessRuleError("Нельзя отправить заказ в доставку без назначенного курьера")

        previous_status = order.status
        order.status = new_status
        order.history.append(f"Статус изменен: {previous_status.value} -> {new_status.value}")

        if new_status in {OrderStatus.DELIVERED, OrderStatus.CANCELLED} and order.courier_id is not None:
            self._courier_service.set_status(order.courier_id, CourierStatus.AVAILABLE)

        return order

    def cancel_order(self, order_id: int) -> Order:
        return self.change_status(order_id, OrderStatus.CANCELLED)

    def get_order(self, order_id: int) -> Order:
        return self._order_repository.get_by_id(order_id)

    def list_orders(self) -> List[Order]:
        return self._order_repository.list_all()


class ReportingService:
    def __init__(self, order_service: OrderService, courier_service: CourierService, zone_service: ZoneService) -> None:
        self._order_service = order_service
        self._courier_service = courier_service
        self._zone_service = zone_service

    def build_summary(self) -> str:
        orders = self._order_service.list_orders()
        couriers = self._courier_service.list_couriers()
        zones = self._zone_service.list_zones()

        lines = [
            "=== Сводка системы ===",
            f"Зон доставки: {len(zones)}",
            f"Курьеров: {len(couriers)}",
            f"Заказов: {len(orders)}",
        ]

        for status in OrderStatus:
            count = sum(1 for order in orders if order.status == status)
            lines.append(f"Заказов в статусе '{status.value}': {count}")

        for status in CourierStatus:
            count = sum(1 for courier in couriers if courier.status == status)
            lines.append(f"Курьеров в статусе '{status.value}': {count}")

        return "\n".join(lines)
