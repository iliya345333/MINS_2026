from __future__ import annotations

import uuid

import grpc

import core_pb2
import core_pb2_grpc
from common.tracing import metadata_with_trace_id


class ConsoleClient:
    def __init__(self, target: str = "127.0.0.1:50051") -> None:
        self._channel = grpc.insecure_channel(target)
        self._stub = core_pb2_grpc.CoreServiceStub(self._channel)

    def _meta(self):
        return metadata_with_trace_id(str(uuid.uuid4()))

    def _print_grpc_error(self, exc: grpc.RpcError):
        print(f"Ошибка gRPC: {exc.code().name}")
        print(f"Описание: {exc.details()}")

    def _read_int(self, prompt: str):
        value = input(prompt).strip()

        try:
            return int(value)
        except ValueError:
            print("Ошибка: нужно ввести целое число.")
            return None

    def run(self):
        while True:
            self.print_menu()
            choice = input("Выберите пункт меню: ").strip()

            if choice == "1":
                self.show_zones()
            elif choice == "2":
                self.show_couriers()
            elif choice == "3":
                self.create_order()
            elif choice == "4":
                self.show_orders()
            elif choice == "5":
                self.change_status()
            elif choice == "6":
                self.set_strategy("fast")
            elif choice == "7":
                self.set_strategy("default")
            elif choice == "8":
                self.assign_courier()
            elif choice == "9":
                self.quick_estimate()
            elif choice == "0":
                print("Выход из программы.")
                break
            else:
                print("Такого пункта меню нет.")

    def print_menu(self):
        print("\n===== МЕНЮ =====")
        print("1. Показать зоны")
        print("2. Показать курьеров")
        print("3. Создать заказ")
        print("4. Показать заказы")
        print("5. Назначить статус заказу")
        print("6. Переключить стратегию на быструю")
        print("7. Переключить стратегию на обычную")
        print("8. Назначить курьера")
        print("9. Быстрый примерный расчет стоимости")
        print("0. Выход")

    def show_zones(self):
        try:
            response = self._stub.ListZones(
                core_pb2.Empty(),
                metadata=self._meta(),
            )
        except grpc.RpcError as exc:
            self._print_grpc_error(exc)
            return

        print("\nЗоны доставки:")

        if not response.zones:
            print("Список зон пуст.")
            return

        for zone in response.zones:
            print(f"ID: {zone.id}, Название: {zone.name}, ETA: {zone.eta}")

    def show_couriers(self):
        try:
            response = self._stub.ListCouriers(
                core_pb2.Empty(),
                metadata=self._meta(),
            )
        except grpc.RpcError as exc:
            self._print_grpc_error(exc)
            return

        print("\nКурьеры:")

        if not response.couriers:
            print("Список курьеров пуст.")
            return

        for courier in response.couriers:
            print(f"ID: {courier.id}, Имя: {courier.name}, Доступен: {courier.available}")

    def create_order(self):
        customer = input("Введите имя клиента: ").strip()

        zone_id = self._read_int("Введите ID зоны: ")
        if zone_id is None:
            return

        items_raw = input("Введите товары через запятую: ").strip()
        items = [item.strip() for item in items_raw.split(",") if item.strip()]

        try:
            response = self._stub.CreateOrder(
                core_pb2.CreateOrderRequest(
                    customer=customer,
                    zone_id=zone_id,
                    items=items,
                ),
                metadata=self._meta(),
            )
        except grpc.RpcError as exc:
            self._print_grpc_error(exc)
            return

        print(response.message)
        print(f"Заказ создан. ID = {response.order.id}")

    def show_orders(self):
        try:
            response = self._stub.ListOrders(
                core_pb2.Empty(),
                metadata=self._meta(),
            )
        except grpc.RpcError as exc:
            self._print_grpc_error(exc)
            return

        print("\nЗаказы:")

        if not response.orders:
            print("Список заказов пуст.")
            return

        for order in response.orders:
            courier_id = order.courier_id if order.courier_id != 0 else None
            print(
                f"ID: {order.id}, Клиент: {order.customer}, Зона: {order.zone_id}, "
                f"Товары: {', '.join(order.items)}, Статус: {order.status}, "
                f"Курьер: {courier_id}, ETA: {order.eta}, История: {list(order.history)}"
            )

    def change_status(self):
        print("Доступные статусы: created, assigned, delivering, delivered, cancelled")

        order_id = self._read_int("Введите ID заказа: ")
        if order_id is None:
            return

        status = input("Введите новый статус: ").strip()

        try:
            response = self._stub.ChangeStatus(
                core_pb2.ChangeStatusRequest(
                    order_id=order_id,
                    status=status,
                ),
                metadata=self._meta(),
            )
        except grpc.RpcError as exc:
            self._print_grpc_error(exc)
            return

        print(response.message)

    def set_strategy(self, mode: str):
        try:
            response = self._stub.SetStrategy(
                core_pb2.SetStrategyRequest(mode=mode),
                metadata=self._meta(),
            )
        except grpc.RpcError as exc:
            self._print_grpc_error(exc)
            return

        print(response.message)

    def assign_courier(self):
        order_id = self._read_int("Введите ID заказа: ")
        if order_id is None:
            return

        try:
            response = self._stub.AssignCourier(
                core_pb2.AssignCourierRequest(order_id=order_id),
                metadata=self._meta(),
            )
        except grpc.RpcError as exc:
            self._print_grpc_error(exc)
            return

        print(response.message)

    def quick_estimate(self):
        print("\nБыстрый примерный расчет стоимости заказа")

        customer = input("Введите имя клиента: ").strip()

        zone_id = self._read_int("Введите ID зоны: ")
        if zone_id is None:
            return

        items_raw = input("Введите товары через запятую: ").strip()

        urgent = input("Срочная доставка? (yes/no): ").strip().lower() == "yes"
        big_order = input("Крупный заказ? (yes/no): ").strip().lower() == "yes"
        promo_day = input("Сегодня пятница? (yes/no): ").strip().lower() == "yes"

        items = [item.strip() for item in items_raw.split(",") if item.strip()]

        try:
            response = self._stub.QuickEstimate(
                core_pb2.QuickEstimateRequest(
                    customer=customer,
                    zone_id=zone_id,
                    items=items,
                    urgent=urgent,
                    big_order=big_order,
                    promo_day=promo_day,
                ),
                metadata=self._meta(),
            )
        except grpc.RpcError as exc:
            self._print_grpc_error(exc)
            return

        print("\n--- Примерный расчет ---")
        print(f"Клиент: {customer}")
        print(f"Зона: {response.zone_name}")
        print(f"Количество товаров: {response.item_count}")
        print(f"Примерная стоимость: {response.total} руб.")
        print(f"Примерный ETA: {response.eta} мин.")
        print("Расчет выполнен отдельно и в систему не сохранен.")


if __name__ == "__main__":
    ConsoleClient().run()