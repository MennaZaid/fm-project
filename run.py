import sys

import fm
import draw


def cmd_pass(path):
    cells, nets, init = fm.parse_netlist(path)
    side = {c: (0 if c in init else 1) for c in cells}
    side, _ = fm.fm_pass(cells, nets, side)
    print(fm.format_partition(side, nets))


def cmd_part(path):
    cells, nets, _ = fm.parse_netlist(path)
    side, _ = fm.partition(cells, nets, time_budget=30)
    print(fm.format_partition(side, nets))


def cmd_draw(path, partition_path):
    cells, nets, _ = fm.parse_netlist(path)
    side = fm.parse_partition(partition_path)
    print(draw.to_svg(cells, nets, side))


def main():
    if len(sys.argv) < 3:
        print("usage: python run.py pass|part FILE  or  python run.py draw FILE PARTITION")
        sys.exit(1)

    command = sys.argv[1]
    if command == "pass":
        cmd_pass(sys.argv[2])
    elif command == "part":
        cmd_part(sys.argv[2])
    elif command == "draw" and len(sys.argv) >= 4:
        cmd_draw(sys.argv[2], sys.argv[3])
    else:
        print("unknown command:", command)
        sys.exit(1)


if __name__ == "__main__":
    main()
