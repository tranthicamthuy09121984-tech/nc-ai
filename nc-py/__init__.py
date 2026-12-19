"""SDK và CLI cho @nc-ai/techai."""

from __future__ import annotations

import sys
from dataclasses import dataclass

VERSION = "0.3.0"


@dataclass
class TechAIClient:
    """Đối tượng client của TechAI."""

    name: str = "User"

    def greet(self) -> str:
        """Trả về lời chào kèm tên đã cấu hình."""
        return f"Xin chào {self.name}, @nc-ai/techai đã sẵn sàng!"


def create_tech_ai(name: str = "User") -> TechAIClient:
    """Khởi tạo một client @nc-ai/techai."""
    return TechAIClient(name=name)


def main() -> None:
    """Điểm vào CLI của techai trên Python."""
    args = sys.argv[1:]
    if "-v" in args or "--version" in args:
        print(f"techai v{VERSION}")
        return

    name = "User"
    for flag in ("-n", "--name"):
        if flag in args:
            idx = args.index(flag)
            if idx + 1 < len(args):
                name = args[idx + 1]
            break

    print(create_tech_ai(name).greet())