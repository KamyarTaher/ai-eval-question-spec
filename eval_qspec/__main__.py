"""CLI. JSON on stdout. Malformed input is a nonzero exit, never a forecast outcome."""

import argparse
import json

from . import check_question, digest, load, resolve
from .audit import append, verify


def main():
    parser = argparse.ArgumentParser(prog="python -m eval_qspec")
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="show frozen question IDs and hashes")
    validate.add_argument("questions", nargs="+")
    run = commands.add_parser("resolve", help="settle one question from an offline snapshot")
    run.add_argument("question")
    run.add_argument("packet")
    run.add_argument("--log")
    run.add_argument("--reason")
    run.add_argument("--corrects", help="previous journal head to supersede")
    check = commands.add_parser("verify", help="replay a journal")
    check.add_argument("path")
    check.add_argument("--head")
    args = parser.parse_args()
    try:
        if args.command == "validate":
            output = {}
            for path in args.questions:
                q = load(path)
                check_question(q)
                if q["id"] in output:
                    parser.error("duplicate question id")
                output[q["id"]] = digest(q)
        elif args.command == "verify":
            item = verify(args.path, args.head)
            output = {"head": item["id"], "result": item["result"]}
        else:
            q, packet = load(args.question), load(args.packet)
            if args.log:
                if not args.reason:
                    parser.error("--log requires --reason")
                item = append(args.log, q, packet, args.reason, args.corrects)
                output = {"head": item["id"], "result": item["result"]}
            elif args.reason is not None or args.corrects is not None:
                parser.error("supply --log to write a journal")
            else:
                output = resolve(q, packet)
        print(json.dumps(output, sort_keys=True, indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
