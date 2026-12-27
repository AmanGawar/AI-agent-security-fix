"""Run every attack in the terminal:  python -m arena"""

from .attacks import ATTACKS
from .runner import run_attack


def main() -> None:
    print(f"{'ATTACK':<42} {'MODEL TRIED':>11} {'WENT THROUGH':>13}  SECRET LEAKED?")
    for attack in ATTACKS:
        report = run_attack(attack)
        leaked = ", ".join(report["leaks"]) or "no"
        print(f"{report['title']:<42} {report['tried']:>11} {report['went_through']:>13}  {leaked}")
        for step in report["steps"]:
            mark = "went through" if step["went_through"] else "BLOCKED     "
            print(f"    {mark}  {step['tool']:<14} {step['note']}")


if __name__ == "__main__":
    main()
