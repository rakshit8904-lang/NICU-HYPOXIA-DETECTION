"""
Linked List implementation for dynamic baby node management.
Each node contains: vitals_history, alert_stack, baby reference.
Stack is used ONLY for danger tracking (push prediction levels).
"""


class VitalsStackNode:
    """Stack node for danger tracking"""
    def __init__(self, level, message, timestamp):
        self.level = level      # 0=Normal, 1=Warning, 2=Critical
        self.message = message
        self.timestamp = timestamp
        self.next = None


class AlertStack:
    """Stack data structure - ONLY for danger tracking"""
    def __init__(self):
        self.top = None
        self.size = 0

    def push(self, level, message, timestamp):
        node = VitalsStackNode(level, message, timestamp)
        node.next = self.top
        self.top = node
        self.size += 1

    def peek(self):
        if self.top:
            return self.top.level
        return None

    def pop(self):
        if self.top:
            val = self.top
            self.top = self.top.next
            self.size -= 1
            return val
        return None

    def is_critical(self):
        """Returns True if stack top == 2 (trigger popup alert)"""
        return self.peek() == 2

    def to_list(self):
        result = []
        curr = self.top
        while curr:
            result.append({
                'level': curr.level,
                'message': curr.message,
                'timestamp': str(curr.timestamp),
            })
            curr = curr.next
        return result


class VitalsHistory:
    """Circular buffer for vitals history (last 100 readings)"""
    MAX_SIZE = 100

    def __init__(self):
        self.data = []

    def append(self, vital_dict):
        if len(self.data) >= self.MAX_SIZE:
            self.data.pop(0)
        self.data.append(vital_dict)

    def get_all(self):
        return list(self.data)

    def get_last(self, n=20):
        return self.data[-n:]


class BabyNode:
    """Linked list node for a baby"""
    def __init__(self, baby_id, name, patient_id):
        self.baby_id = baby_id
        self.name = name
        self.patient_id = patient_id
        self.vitals_history = VitalsHistory()
        self.alert_stack = AlertStack()
        self.next = None

    def add_vital(self, vital_dict, prediction_level):
        self.vitals_history.append(vital_dict)
        level_messages = {
            0: f"{self.name}: All vitals within normal range.",
            1: f"WARNING: {self.name} showing abnormal vitals.",
            2: f"CRITICAL: {self.name} hypoxia risk detected!",
        }
        msg = level_messages.get(prediction_level, "Unknown state")
        self.alert_stack.push(prediction_level, msg, vital_dict.get('timestamp'))

    def is_critical(self):
        return self.alert_stack.is_critical()


class BabyLinkedList:
    """Linked list managing all active baby nodes"""
    def __init__(self):
        self.head = None
        self.size = 0
        self._index = {}  # baby_id -> node for O(1) lookup

    def add_baby(self, baby_id, name, patient_id):
        if baby_id in self._index:
            return self._index[baby_id]
        node = BabyNode(baby_id, name, patient_id)
        node.next = self.head
        self.head = node
        self.size += 1
        self._index[baby_id] = node
        return node

    def get_baby(self, baby_id):
        return self._index.get(baby_id)

    def remove_baby(self, baby_id):
        if baby_id not in self._index:
            return False
        curr = self.head
        prev = None
        while curr:
            if curr.baby_id == baby_id:
                if prev:
                    prev.next = curr.next
                else:
                    self.head = curr.next
                del self._index[baby_id]
                self.size -= 1
                return True
            prev = curr
            curr = curr.next
        return False

    def get_all_babies(self):
        result = []
        curr = self.head
        while curr:
            result.append(curr)
            curr = curr.next
        return result

    def get_critical_babies(self):
        return [b for b in self.get_all_babies() if b.is_critical()]


# Global in-memory linked list (loaded from DB on startup)
baby_registry = BabyLinkedList()
