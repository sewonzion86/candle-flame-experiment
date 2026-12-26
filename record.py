import argparse
import time

import serial


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("port")
    parser.add_argument("file")
    parser.add_argument("--seconds", type=float, default=20.0)
    parser.add_argument("--stop-above", type=float, default=60.0)
    args = parser.parse_args()
    with serial.Serial(args.port, 115200, timeout=1) as board, open(args.file, "w") as out:
        time.sleep(2)
        board.reset_input_buffer()
        board.readline()
        end = time.monotonic() + args.seconds
        lines = 0
        while time.monotonic() < end:
            line = board.readline().decode("ascii", "replace").strip()
            if not line:
                continue
            out.write(line + "\n")
            lines += 1
            parts = line.split(",")
            if len(parts) == 3 and parts[0].isdigit() and float(parts[2]) > args.stop_above:
                print(f"stopped: the board is at {parts[2]} C")
                break
    print(f"{lines} lines written to {args.file}")


if __name__ == "__main__":
    main()
