from __future__ import annotations

import logging
from concurrent import futures
from typing import Dict

import grpc

import core_pb2
import core_pb2_grpc
from common.tracing import configure_logging, extract_trace_id
from core_service.models import Order
from core_service.reference_client import ReferenceClient, ReferenceServiceError


class CoreService(core_pb2_grpc.CoreServiceServicer):
    VALID_STATUSES = ["created", "assigned", "delivering", "delivered", "cancelled"]

    def __init__(self, reference_target: str = "127.0.0.1:50052") -> None:
        self._reference = ReferenceClient(reference_target)
        self._orders: Dict[int, Order] = {}
        self._next_id = 1
        self._strategy = "default"

    def _to_proto_order(self, order: Order) -> core_pb2.Order:
        return core_pb2.Order(
            id=order.id,
            customer=order.customer,
            zone_id=order.zone_id,
            items=order.items,
            status=order.status,
            courier_id=order.courier_id or 0,
            eta=order.eta,
            history=order.history,
        )

    def _calculate_eta(self, base_eta: int) -> int:
        if self._strategy == "fast":
            return max(10, base_eta - 10)
        return base_eta

    def CreateOrder(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info(
            "trace_id=%s CreateOrder customer=%s zone_id=%s",
            trace_id,
            request.customer,
            request.zone_id,
        )

        if not request.customer.strip():
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Имя клиента не может быть пустым.",
            )

        if request.zone_id <= 0:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "ID зоны должен быть положительным числом.",
            )

        if len(request.items) == 0:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Список товаров не может быть пустым.",
            )

        try:
            zone_response = self._reference.get_zone(request.zone_id, trace_id)
        except ReferenceServiceError as exc:
            context.abort(exc.code, str(exc))

        order = Order(
            id=self._next_id,
            customer=request.customer,
            zone_id=request.zone_id,
            items=list(request.items),
            eta=self._calculate_eta(zone_response.zone.eta),
        )
        order.add_history(f"Order created. ETA: {order.eta} min")

        self._orders[order.id] = order
        self._next_id += 1

        return core_pb2.OrderResponse(
            success=True,
            message="Заказ создан.",
            order=self._to_proto_order(order),
        )

    def ChangeStatus(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info(
            "trace_id=%s ChangeStatus order_id=%s status=%s",
            trace_id,
            request.order_id,
            request.status,
        )

        if request.order_id <= 0:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "ID заказа должен быть положительным числом.",
            )

        if request.status not in self.VALID_STATUSES:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Недопустимый статус.",
            )

        order = self._orders.get(request.order_id)

        if order is None:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                "Заказ не найден.",
            )

        order.status = request.status
        order.add_history(f"Status changed to {request.status}")

        return core_pb2.OrderResponse(
            success=True,
            message="Статус изменен.",
            order=self._to_proto_order(order),
        )

    def AssignCourier(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info(
            "trace_id=%s AssignCourier order_id=%s",
            trace_id,
            request.order_id,
        )

        if request.order_id <= 0:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "ID заказа должен быть положительным числом.",
            )

        order = self._orders.get(request.order_id)

        if order is None:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                "Заказ не найден.",
            )

        try:
            courier_response = self._reference.reserve_available_courier(trace_id)
        except ReferenceServiceError as exc:
            context.abort(exc.code, str(exc))

        order.courier_id = courier_response.courier.id
        order.status = "assigned"
        order.add_history(f"Courier {order.courier_id} assigned")

        return core_pb2.OrderResponse(
            success=True,
            message="Курьер назначен.",
            order=self._to_proto_order(order),
        )

    def SetStrategy(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info(
            "trace_id=%s SetStrategy mode=%s",
            trace_id,
            request.mode,
        )

        if request.mode not in {"default", "fast"}:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Доступны только режимы default и fast.",
            )

        self._strategy = request.mode

        return core_pb2.SimpleResponse(
            success=True,
            message=f"Установлена стратегия {request.mode}.",
        )

    def ListOrders(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info("trace_id=%s ListOrders", trace_id)

        return core_pb2.ListOrdersResponse(
            orders=[self._to_proto_order(order) for order in self._orders.values()]
        )

    def ListZones(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info("trace_id=%s ListZones", trace_id)

        try:
            response = self._reference.list_zones(trace_id)
        except ReferenceServiceError as exc:
            context.abort(exc.code, str(exc))

        zones = [
            core_pb2.Zone(
                id=z.id,
                name=z.name,
                eta=z.eta,
            )
            for z in response.zones
        ]

        return core_pb2.ListZonesResponse(
            success=True,
            message="OK",
            zones=zones,
        )

    def ListCouriers(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info("trace_id=%s ListCouriers", trace_id)

        try:
            response = self._reference.list_couriers(trace_id)
        except ReferenceServiceError as exc:
            context.abort(exc.code, str(exc))

        couriers = [
            core_pb2.Courier(
                id=c.id,
                name=c.name,
                available=c.available,
            )
            for c in response.couriers
        ]

        return core_pb2.ListCouriersResponse(
            success=True,
            message="OK",
            couriers=couriers,
        )

    def QuickEstimate(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info(
            "trace_id=%s QuickEstimate customer=%s zone_id=%s",
            trace_id,
            request.customer,
            request.zone_id,
        )

        if not request.customer.strip():
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Имя клиента не может быть пустым.",
            )

        if request.zone_id <= 0:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "ID зоны должен быть положительным числом.",
            )

        if len(request.items) == 0:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Список товаров не может быть пустым.",
            )

        try:
            zone_response = self._reference.get_zone(request.zone_id, trace_id)
        except ReferenceServiceError as exc:
            context.abort(exc.code, str(exc))

        items = list(request.items)

        total = 199

        if zone_response.zone.id == 1:
            total += 80
        elif zone_response.zone.id == 2:
            total += 140
        elif zone_response.zone.id == 3:
            total += 120
        else:
            total += 500

        if len(items) == 1:
            total += 45
        elif len(items) == 2:
            total += 90
        elif len(items) == 3:
            total += 120
        elif len(items) == 4:
            total += 160
        elif len(items) == 5:
            total += 210
        else:
            total += len(items) * 55 + 170

        if request.urgent:
            total += 249

        if request.big_order:
            total += 315

        if request.promo_day:
            total -= 111

        if zone_response.zone.eta > 35:
            total += 75

        if request.customer:
            if request.customer[0].lower() in [
                "a",
                "e",
                "i",
                "o",
                "u",
                "а",
                "е",
                "ё",
                "и",
                "о",
                "у",
                "ы",
                "э",
                "ю",
                "я",
            ]:
                total += 13
            else:
                total += 7

        if len(request.customer) > 10:
            total += 33

        if request.urgent and request.big_order:
            total += 101

        if len(items) > 7 and request.promo_day:
            total -= 17

        if total < 0:
            total = 0

        return core_pb2.EstimateResponse(
            success=True,
            message="Расчет выполнен.",
            total=total,
            eta=zone_response.zone.eta,
            zone_name=zone_response.zone.name,
            item_count=len(items),
        )


def serve(
    host: str = "127.0.0.1",
    port: int = 50051,
    reference_target: str = "127.0.0.1:50052",
):
    configure_logging("core-service")

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    core_pb2_grpc.add_CoreServiceServicer_to_server(
        CoreService(reference_target),
        server,
    )

    server.add_insecure_port(f"{host}:{port}")
    server.start()

    logging.info("Core service started on %s:%s", host, port)
    logging.info("Core service uses reference service at %s", reference_target)

    server.wait_for_termination()


if __name__ == "__main__":
    serve()