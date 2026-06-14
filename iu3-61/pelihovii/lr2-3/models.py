
from dataclasses import dataclass, field
from typing import List, Optional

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

@dataclass
class Order:
    id: int
    customer: str
    zone_id: int
    items: List[str]
    status: str = "created"
    courier_id: Optional[int] = None
    history: List[str] = field(default_factory=list)
