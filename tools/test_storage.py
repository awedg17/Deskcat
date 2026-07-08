import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from storage.todo_storage import TodoStorage

TodoStorage.add("Belajar Python", "2026-07-10")

print(TodoStorage.load())