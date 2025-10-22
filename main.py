from pathlib import Path
from game import Game


if __name__ == "__main__":
    project_root = Path(__file__).parent
    Game(project_root).run()

