import json
import sys

from .agents import investigate, rank_local
from .store import activity, database


def main():
    if sys.argv[1] == "--rank":
        print(json.dumps(rank_local(**json.loads(sys.argv[2]))))
        return

    def log(agent, task):
        with database() as db:
            activity(db, sys.argv[2], agent, task)

    print(json.dumps(investigate(sys.argv[1], log)))


if __name__ == "__main__":
    main()
