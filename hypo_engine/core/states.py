from enum import Enum


class StageMode(str, Enum):
    SINGLE = "single"   # Один общий workspace без ветвления
    TREE = "tree"       # Дерево гипотез с произвольной глубиной


class StageStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"


class HypothesisStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    VERIFYING = "verifying"
    VERIFIED = "verified"
    FAILED = "failed"
    FROZEN = "frozen"   # Тупиковая ветка — заморожена, но не удалена
    MERGED = "merged"   # Слита с другой гипотезой
