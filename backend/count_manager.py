"""Beheer van tellingen per familie en genus."""


class CountManager:

    def __init__(self):
        self.counts = {}

    def add(self, family, genus, amount=1):
        """Voeg amount exemplaren toe aan deze familie/genus-combinatie."""
        amount = int(amount)
        if amount < 1:
            return

        key = (family, genus)
        self.counts[key] = self.counts.get(key, 0) + amount

    def remove(self, family, genus, amount=1):
        """Trek amount exemplaren af, zonder onder nul te gaan."""
        amount = int(amount)
        if amount < 1:
            return

        key = (family, genus)
        current = self.counts.get(key, 0)
        if current <= 0:
            return

        remaining = max(0, current - amount)
        if remaining == 0:
            self.counts.pop(key, None)
        else:
            self.counts[key] = remaining

    def get_total(self):
        return sum(self.counts.values())

    def get_all(self):
        return self.counts

    def get_count(self, family, genus):
        """Geef de telling voor één familie/genus-combinatie terug."""
        return self.counts.get((family, genus), 0)

    def reset_count(self, family, genus):
        """Wis de sessietelling nadat die is opgeslagen."""
        self.counts.pop((family, genus), None)
