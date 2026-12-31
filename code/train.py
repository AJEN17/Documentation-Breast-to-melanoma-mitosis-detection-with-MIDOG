"""Command-line entry point for training the MIDOG++ detector."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path, help="JSON listing only your permitted inputs")
    parser.add_argument("--out", required=True, type=Path, help="New output directory")
    parser.add_argument("--recipe", required=True, choices=("v2.8", "auxiliary", "adapt"))
    parser.add_argument("--arm", choices=("A", "B", "C", "CE"), help="Required for adapt")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", choices=("mps", "cpu"), default="mps")
    parser.add_argument("--updates", type=int, help="Optional lower update cap for a small run")
    parser.add_argument("--checkpoint-every", type=int, help="Optional checkpoint interval in updates")
    args = parser.parse_args()
    from midog_ce.training import train

    result = train(**vars(args))
    print(f"Finished {result['updates']} updates. Checkpoint: {args.out / result['checkpoint']}")


if __name__ == "__main__":
    main()
