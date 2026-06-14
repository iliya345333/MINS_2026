from __future__ import annotations

import grpc

import reference_pb2
import reference_pb2_grpc
from common.tracing import metadata_with_trace_id


class ReferenceServiceError(Exception):
    def __init__(self, message: str, code=grpc.StatusCode.UNAVAILABLE):
        super().__init__(message)
        self.code = code


class ReferenceClient:
    def __init__(self, target: str) -> None:
        self._target = target

    def _stub(self):
        channel = grpc.insecure_channel(self._target)
        return channel, reference_pb2_grpc.ReferenceServiceStub(channel)

    def get_zone(self, zone_id: int, trace_id: str):
        channel, stub = self._stub()
        try:
            return stub.GetZone(
                reference_pb2.GetZoneRequest(zone_id=zone_id),
                metadata=metadata_with_trace_id(trace_id),
                timeout=2,
            )
        except grpc.RpcError as exc:
            code = exc.code()
            message = exc.details() or "Ошибка справочного сервиса."

            if code == grpc.StatusCode.NOT_FOUND:
                raise ReferenceServiceError(message, grpc.StatusCode.NOT_FOUND) from exc

            if code == grpc.StatusCode.INVALID_ARGUMENT:
                raise ReferenceServiceError(message, grpc.StatusCode.INVALID_ARGUMENT) from exc

            raise ReferenceServiceError(
                "Справочный сервис недоступен. Попробуйте позже.",
                grpc.StatusCode.UNAVAILABLE,
            ) from exc
        finally:
            channel.close()

    def list_zones(self, trace_id: str):
        channel, stub = self._stub()
        try:
            return stub.ListZones(
                reference_pb2.Empty(),
                metadata=metadata_with_trace_id(trace_id),
                timeout=2,
            )
        except grpc.RpcError as exc:
            raise ReferenceServiceError(
                "Справочный сервис недоступен. Невозможно получить список зон.",
                grpc.StatusCode.UNAVAILABLE,
            ) from exc
        finally:
            channel.close()

    def list_couriers(self, trace_id: str):
        channel, stub = self._stub()
        try:
            return stub.ListCouriers(
                reference_pb2.Empty(),
                metadata=metadata_with_trace_id(trace_id),
                timeout=2,
            )
        except grpc.RpcError as exc:
            raise ReferenceServiceError(
                "Справочный сервис недоступен. Невозможно получить список курьеров.",
                grpc.StatusCode.UNAVAILABLE,
            ) from exc
        finally:
            channel.close()

    def reserve_available_courier(self, trace_id: str):
        channel, stub = self._stub()
        try:
            return stub.ReserveAvailableCourier(
                reference_pb2.Empty(),
                metadata=metadata_with_trace_id(trace_id),
                timeout=2,
            )
        except grpc.RpcError as exc:
            code = exc.code()
            message = exc.details() or "Ошибка справочного сервиса."

            if code == grpc.StatusCode.RESOURCE_EXHAUSTED:
                raise ReferenceServiceError(
                    message,
                    grpc.StatusCode.RESOURCE_EXHAUSTED,
                ) from exc

            raise ReferenceServiceError(
                "Справочный сервис недоступен. Невозможно назначить курьера.",
                grpc.StatusCode.UNAVAILABLE,
            ) from exc
        finally:
            channel.close()