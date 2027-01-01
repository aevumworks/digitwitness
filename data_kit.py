"""Offline dispatch for the explicitly bundled data-delivery commands."""

import importlib
import sys

COMMANDS = {
    "bins": "equal_width_binary64",
    "duration": "duration_unit_receipt",
    "decimal-round": "decimal_round_receipt",
    "ordered-table": "ordered_table_receipt",
    "csv-join-pairs": "csv_left_join_pairs",
    "csv-join-review": "csv_left_join_review",
    "hierarchical-csv": "hierarchical_csv_receipt",
    "fixed-byte": "fixed_byte_roster",
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("DigitWitness data kit (local source build)\n"
              "python digitwitness-data-kit.pyz COMMAND --help\n"
              "Commands: " + ", ".join(COMMANDS))
        return 0
    name = sys.argv[1]
    if name not in COMMANDS:
        print("Unknown bundled command; use --help.", file=sys.stderr)
        return 2
    # Dispatch only the fixed bundled module, not arbitrary user module names.
    sys.argv = [name, *sys.argv[2:]]
    return importlib.import_module(COMMANDS[name]).main()


if __name__ == "__main__":
    raise SystemExit(main())
