from __future__ import annotations

from exceptions import AppError, ValidationError
from models import OrderStatus
from services import CourierService, OrderService, ReportingService, ZoneService


class ConsoleApp:
    def __init__(
        self,
        zone_service: ZoneService,
        courier_service: CourierService,
        order_service: OrderService,
        reporting_service: ReportingService,
    ) -> None:
        self._zone_service = zone_service
        self._courier_service = courier_service
        self._order_service = order_service
        self._reporting_service = reporting_service
        self._commands = {
            "1": self._create_zone,
            "2": self._show_zones,
            "3": self._create_courier,
            "4": self._show_couriers,
            "5": self._create_order,
            "6": self._show_orders,
            "7": self._assign_courier,
            "8": self._change_order_status,
            "9": self._show_order_history,
            "10": self._show_summary,
            "0": self._exit,
        }
        self._is_running = True

    def run(self) -> None:
        print("Система службы доставки еды")
        while self._is_running:
            self._print_menu()
            command = input("Выберите действие: ").strip()
            handler = self._commands.get(command)
            if handler is None:
                print("Неизвестная команда")
                continue
            try:
                handler()
            except AppError as error:
                print(f"Ошибка: {error}")
            except ValueError:
                print("Ошибка: ожидалось число в числовом поле")
            print()

    def _print_menu(self) -> None:
        print("\n1. Добавить зону")
        print("2. Показать зоны")
        print("3. Добавить курьера")
        print("4. Показать курьеров")
        print("5. Создать заказ")
        print("6. Показать заказы")
        print("7. Назначить курьера")
        print("8. Изменить статус заказа")
        print("9. История заказа")
        print("10. Сводка")
        print("0. Выход")

    def _create_zone(self) -> None:
        name = input("Название зоны: ").strip()
        minutes = int(input("Время доставки по зоне (мин): ").strip())
        zone = self._zone_service.create_zone(name, minutes)
        print(f"Зона добавлена: id={zone.id}, name={zone.name}, eta={zone.estimated_minutes}")

    def _show_zones(self) -> None:
        zones = self._zone_service.list_zones()
        if not zones:
            print("Зон нет")
            return
        for zone in zones:
            print(f"#{zone.id}: {zone.name}, {zone.estimated_minutes} мин")

    def _create_courier(self) -> None:
        name = input("Имя курьера: ").strip()
        transport = input("Транспорт: ").strip()
        courier = self._courier_service.create_courier(name, transport)
        print(f"Курьер добавлен: id={courier.id}, name={courier.name}, transport={courier.transport}")

    def _show_couriers(self) -> None:
        couriers = self._courier_service.list_couriers()
        if not couriers:
            print("Курьеров нет")
            return
        for courier in couriers:
            print(f"#{courier.id}: {courier.name}, {courier.transport}, status={courier.status.value}")

    def _create_order(self) -> None:
        customer_name = input("Имя клиента: ").strip()
        address = input("Адрес: ").strip()
        zone_id = int(input("ID зоны: ").strip())
        raw_items = input("Позиции заказа через запятую: ").strip()
        items = [item.strip() for item in raw_items.split(",")]
        order = self._order_service.create_order(customer_name, address, zone_id, items)
        print(
            f"Заказ создан: id={order.id}, customer={order.customer_name}, "
            f"status={order.status.value}, eta={order.estimated_delivery_minutes} мин"
        )

    def _show_orders(self) -> None:
        orders = self._order_service.list_orders()
        if not orders:
            print("Заказов нет")
            return
        for order in orders:
            courier_text = str(order.courier_id) if order.courier_id is not None else "не назначен"
            print(
                f"#{order.id}: {order.customer_name}, zone={order.zone_id}, "
                f"status={order.status.value}, courier={courier_text}, eta={order.estimated_delivery_minutes}"
            )

    def _assign_courier(self) -> None:
        order_id = int(input("ID заказа: ").strip())
        courier_id = int(input("ID курьера: ").strip())
        order = self._order_service.assign_courier(order_id, courier_id)
        print(f"К заказу #{order.id} назначен курьер #{order.courier_id}")

    def _change_order_status(self) -> None:
        order_id = int(input("ID заказа: ").strip())
        print("Доступные статусы: created, assigned, cooking, on_the_way, delivered, cancelled")
        raw_status = input("Новый статус: ").strip().lower()
        try:
            new_status = OrderStatus(raw_status)
        except ValueError as error:
            raise ValidationError("Некорректный статус заказа") from error
        order = self._order_service.change_status(order_id, new_status)
        print(f"Новый статус заказа #{order.id}: {order.status.value}")

    def _show_order_history(self) -> None:
        order_id = int(input("ID заказа: ").strip())
        order = self._order_service.get_order(order_id)
        print(f"История заказа #{order.id}:")
        for record in order.history:
            print(f"- {record}")

    def _show_summary(self) -> None:
        print(self._reporting_service.build_summary())

    def _exit(self) -> None:
        self._is_running = False
        print("Выход из программы")
