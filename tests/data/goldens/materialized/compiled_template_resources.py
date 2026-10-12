class Pair:
    __slots__ = ('count', 'label')

    def __init__(self, count, label):
        self.count = count
        self.label = label

class Triple:
    __slots__ = ('enabled', 'count', 'note')

    def __init__(self, enabled, count, note):
        self.enabled = enabled
        self.count = count
        self.note = note
