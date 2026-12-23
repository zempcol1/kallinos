"""Entry point for Kallinos: ``python main.py``.

``python main.py <map>`` goes straight to a map of ``assets/data/maps`` (to look at it; F1 in the
game starts at a point of the story instead).
"""

import sys

from game.game import Game


def main() -> None:
    game = Game()
    if len(sys.argv) > 1:
        game.session.trial = True
        game.state_machine.restart("exploration", {"map": sys.argv[1]})
    game.run()


if __name__ == "__main__":
    main()
