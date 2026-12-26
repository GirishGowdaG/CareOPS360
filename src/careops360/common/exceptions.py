from enum import StrEnum


class Failure(StrEnum):
    CONFIG = "Invalid configuration"
    MISSING = "Input file missing"
    ACCESS = "Cannot read input"
    JSON = "Invalid JSON"
    STRUCTURE = "Expected one JSON object"
    CONTRACT = "Invalid admission fields or timestamp"
