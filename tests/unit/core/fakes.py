class FakeSource:
    def __init__(self, messages):
        self.messages = messages

    def start(self, on_message):
        for message in self.messages:
            on_message(message)


class FakeExtractor:
    def __init__(self, *proposals):
        self.proposals = list(proposals)
        self.seen_tasks = []

    def extract(self, earlier_messages, new_messages, known_tasks):
        self.seen_tasks.append(known_tasks)
        return self.proposals.pop(0)


class FakeApprovalChannel:
    def __init__(self):
        self.requests = []

    def request_approval(self, task, approver):
        self.requests.append((task.id, approver))


class FakeTarget:
    def __init__(self):
        self.items = {}

    def find(self, task_id):
        return self.items.get(task_id)

    def create(self, task):
        external_id = f"item-{len(self.items) + 1}"
        self.items[task.id] = external_id
        return external_id
