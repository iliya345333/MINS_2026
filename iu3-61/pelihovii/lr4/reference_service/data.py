from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class DeliveryZone:
    id: int
    name: str
    eta: int


@dataclass
class Courier:
    id: int
    name: str
    available: bool = True


class ReferenceRepository:
    def __init__(self) -> None:
        self._zones: Dict[int, DeliveryZone] = {
            1: DeliveryZone(1, "Center", 30),
            2: DeliveryZone(2, "North", 40),
            3: DeliveryZone(3, "South", 35),
        }
        self._couriers: Dict[int, Courier] = {
            1: Courier(1, "Ivan", True),
            2: Courier(2, "Petr", True),
        }

    def get_zone(self, zone_id: int) -> Optional[DeliveryZone]:
        return self._zones.get(zone_id)

    def list_zones(self) -> List[DeliveryZone]:
        return list(self._zones.values())

    def list_couriers(self) -> List[Courier]:
        return list(self._couriers.values())

    def reserve_available_courier(self) -> Optional[Courier]:
        for courier in self._couriers.values():
            if courier.available:
                courier.available = False
                return courier
        return None
