
from exceptions import *
class BaseRepo:
    def __init__(self):
        self.data = {}

    def get(self, id):
        if id not in self.data:
            raise EntityNotFoundError()
        return self.data[id]

    def add(self, obj):
        if obj.id in self.data:
            raise DuplicateEntityError()
        self.data[obj.id] = obj
    def delete(self, id):
        raise NotImplementedError()
class ZoneRepo(BaseRepo): 
    def delete(self, id):
        raise Exception("Not supported")
class CourierRepo(BaseRepo): pass
class OrderRepo(BaseRepo): pass
