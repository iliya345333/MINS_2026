class Order:
    def __init__(self, id):
        self.id = id
        self.status = "new"
        self.courier_id = None
        self.observers = []

    def attach(self, observer):
        self.observers.append(observer)

    def notify(self):
        for observer in self.observers:
            observer.update(self)

    def set_status(self, status):
        self.status = status
        self.notify()
        # if self.courier_id:
        #     print(f"[Courier] Order {self.id} assigned to you")

        # if status == "cancelled":
        #     print("[Warehouse] Stop order")