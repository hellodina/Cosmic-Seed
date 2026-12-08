import asyncio
from pathlib import Path

# pygbag only preloads packages that main.py imports itself
import pygame  # noqa: F401

from game import Game


async def main():
    project_root = Path(__file__).parent
    await Game(project_root).run()


if __name__ == "__main__":
    asyncio.run(main())
