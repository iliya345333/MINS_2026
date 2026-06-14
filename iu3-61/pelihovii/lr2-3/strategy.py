
class DeliveryStrategy:
    def calculate(self, zone):
        raise NotImplementedError

class DefaultStrategy(DeliveryStrategy):
    def calculate(self, zone):
        return zone.eta

class FastStrategy(DeliveryStrategy):
    def calculate(self, zone):
        return max(10, zone.eta - 10)


# class BrokenStrategy(DeliveryStrategy):
#     def calculate(self, zone):
#         raise Exception("I don't work")