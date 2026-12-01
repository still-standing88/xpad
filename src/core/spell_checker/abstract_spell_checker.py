from abc import ABC, abstractmethod


class AbstractSpellChecker(ABC):
    @abstractmethod
    def check(self, text):
        return []

    @abstractmethod
    def suggest(self, word):
        return []

    @abstractmethod
    def add_to_dictionary(self, word):
        pass
