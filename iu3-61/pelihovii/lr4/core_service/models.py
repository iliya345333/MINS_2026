from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Order:
    id: int
    customer: str
    zone_id: int
    items: List[str]
    status: str = "created"
    courier_id: Optional[int] = None
    eta: int = 0
    history: List[str] = field(default_factory=list)

    def add_history(self, event: str) -> None:
        self.history.append(event)