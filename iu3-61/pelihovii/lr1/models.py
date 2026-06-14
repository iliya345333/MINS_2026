from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from exceptions import ValidationError


class OrderStatus(Enum):
    CREATED = "created"
    ASSIGNED = "assigned"
    COOKING = "cooking"
    ON_THE_WAY = "on_the_way"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class CourierStatus(Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"


@dataclass(frozen=True)
class DeliveryZone:
    id: int
    name: str
    estimated_minutes: int

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValidationError("Название зоны не может быть пустым")
        if self.estimated_minutes <= 0:
            raise ValidationError("Время доставки по зоне должно быть положительным")


@dataclass
class Courier:
    id: int
    name: str
    transport: str
    status: CourierStatus = CourierStatus.AVAILABLE

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValidationError("Имя курьера не может быть пустым")
        if not self.transport.strip():
            raise ValidationError("Тип транспорта не может быть пустым")


@dataclass
class Order:
    id: int
    customer_name: str
    address: str
    zone_id: int
    items: List[str]
    status: OrderStatus = OrderStatus.CREATED
    courier_id: Optional[int] = None
    estimated_delivery_minutes: Optional[int] = None
    history: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.customer_name.strip():
            raise ValidationError("Имя клиента не может быть пустым")
        if not self.address.strip():
            raise ValidationError("Адрес не может быть пустым")
        if self.zone_id <= 0:
            raise ValidationError("ID зоны должен быть положительным")
        normalized_items = [item.strip() for item in self.items if item.strip()]
        if not normalized_items:
            raise ValidationError("Заказ должен содержать хотя бы одну позицию")
        self.items = normalized_items
