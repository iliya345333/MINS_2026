from __future__ import annotations

import logging
from concurrent import futures

import grpc

import reference_pb2
import reference_pb2_grpc
from common.tracing import configure_logging, extract_trace_id
from reference_service.data import ReferenceRepository


class ReferenceService(reference_pb2_grpc.ReferenceServiceServicer):
    def __init__(self) -> None:
        self._repo = ReferenceRepository()

    def GetZone(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info("trace_id=%s GetZone zone_id=%s", trace_id, request.zone_id)

        if request.zone_id <= 0:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "ID зоны должен быть положительным числом.",
            )

        zone = self._repo.get_zone(request.zone_id)

        if zone is None:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                "Зона не найдена.",
            )

        return reference_pb2.ZoneResponse(
            found=True,
            message="OK",
            zone=reference_pb2.Zone(
                id=zone.id,
                name=zone.name,
                eta=zone.eta,
            ),
        )

    def ListZones(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info("trace_id=%s ListZones", trace_id)

        zones = [
            reference_pb2.Zone(
                id=zone.id,
                name=zone.name,
                eta=zone.eta,
            )
            for zone in self._repo.list_zones()
        ]

        return reference_pb2.ListZonesResponse(
            zones=zones,
        )

    def ListCouriers(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info("trace_id=%s ListCouriers", trace_id)

        couriers = [
            reference_pb2.Courier(
                id=courier.id,
                name=courier.name,
                available=courier.available,
            )
            for courier in self._repo.list_couriers()
        ]

        return reference_pb2.ListCouriersResponse(
            couriers=couriers,
        )

    def ReserveAvailableCourier(self, request, context):
        trace_id = extract_trace_id(context.invocation_metadata())
        logging.info("trace_id=%s ReserveAvailableCourier", trace_id)

        courier = self._repo.reserve_available_courier()

        if courier is None:
            context.abort(
                grpc.StatusCode.RESOURCE_EXHAUSTED,
                "Нет свободных курьеров.",
            )

        return reference_pb2.ReserveCourierResponse(
            success=True,
            message="OK",
            courier=reference_pb2.Courier(
                id=courier.id,
                name=courier.name,
                available=courier.available,
            ),
        )


def serve(host: str = "127.0.0.1", port: int = 50052):
    configure_logging("reference-service")

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    reference_pb2_grpc.add_ReferenceServiceServicer_to_server(
        ReferenceService(),
        server,
    )

    server.add_insecure_port(f"{host}:{port}")
    server.start()

    logging.info("Reference service started on %s:%s", host, port)

    server.wait_for_termination()


if __name__ == "__main__":
    serve()