from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Generic, List, Protocol, TypeVar

from exceptions import DuplicateEntityError, EntityNotFoundError
from models import Courier, DeliveryZone, Order


T = TypeVar("T")


class Repository(Protocol, Generic[T]):
    def add(self, entity: T) -> T:
        ...

    def get_by_id(self, entity_id: int) -> T:
        ...

    def remove(self, entity_id: int) -> None:
        ...

    def list_all(self) -> List[T]:
        ...


class IdGenerator(Protocol):
    def next_id(self) -> int:
        ...


class IncrementalIdGenerator:
    def __init__(self, start: int = 1) -> None:
        self._current = start

    def next_id(self) -> int:
        value = self._current
        self._current += 1
        return value


class InMemoryRepository(Generic[T], ABC):
    def __init__(self) -> None:
        self._storage: Dict[int, T] = {}

    def get_by_id(self, entity_id: int) -> T:
        entity = self._storage.get(entity_id)
        if entity is None:
            raise EntityNotFoundError(f"Сущность с id={entity_id} не найдена")
        return entity

    def remove(self, entity_id: int) -> None:
        if entity_id not in self._storage:
            raise EntityNotFoundError(f"Сущность с id={entity_id} не найдена")
        del self._storage[entity_id]

    def list_all(self) -> List[T]:
        return list(self._storage.values())

    @abstractmethod
    def add(self, entity: T) -> T:
        raise NotImplementedError


class ZoneRepository(InMemoryRepository[DeliveryZone]):
    def add(self, entity: DeliveryZone) -> DeliveryZone:
        if entity.id in self._storage:
            raise DuplicateEntityError(f"Зона с id={entity.id} уже существует")
        if any(zone.name.lower() == entity.name.lower() for zone in self._storage.values()):
            raise DuplicateEntityError(f"Зона '{entity.name}' уже существует")
        self._storage[entity.id] = entity
        return entity


class CourierRepository(InMemoryRepository[Courier]):
    def add(self, entity: Courier) -> Courier:
        if entity.id in self._storage:
            raise DuplicateEntityError(f"Курьер с id={entity.id} уже существует")
        if any(courier.name.lower() == entity.name.lower() for courier in self._storage.values()):
            raise DuplicateEntityError(f"Курьер '{entity.name}' уже существует")
        self._storage[entity.id] = entity
        return entity


class OrderRepository(InMemoryRepository[Order]):
    def add(self, entity: Order) -> Order:
        if entity.id in self._storage:
            raise DuplicateEntityError(f"Заказ с id={entity.id} уже существует")
        self._storage[entity.id] = entity
        return entity
