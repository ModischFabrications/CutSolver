"""Compare single-size purchases for a cut list, one saved solve at a time."""

import argparse
from hashlib import sha256
from pathlib import Path

from app.settings import solverSettings, version
from app.solver.data.Job import Job

from .jobs import Jobs, encode

OWNER = 1  # One operator, one private directory.
DATABASE = Path(__file__).resolve().parent / "comparison.sqlite3"


def alternatives(path, lengths):
    template = Job.model_validate_json(path.read_bytes())
    if len(template.stocks) != 1 or template.stocks[0].quantity is not None:
        raise SystemExit("Start with one unlimited stock size.")
    if len(set(lengths)) != len(lengths):
        raise SystemExit("List each length once.")
    batches = {}
    for length in lengths:
        job = template.model_dump(mode="json")
        job["stocks"] = [{"length": length}]
        batch = {
            "job": Job.model_validate(job).model_dump(mode="json"),
            "lengths": lengths,  # Catch a missing option when resuming.
            "version": version,
            "settings": solverSettings.model_dump(mode="json"),
        }
        encode(batch)  # Check every input fits before creating the queue.
        batches[str(length)] = batch
    return batches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("queue", "one", "work", "show"))
    parser.add_argument("job", type=Path)
    parser.add_argument("lengths", nargs="+", type=int)
    args = parser.parse_args()
    try:
        batches = alternatives(args.job, args.lengths)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    queue = Jobs(DATABASE)
    if args.action == "queue":
        try:
            queue.init()
        except FileExistsError:
            raise SystemExit("Queue exists. Use show to inspect it.") from None
        for key, batch in batches.items():
            queue.submit(OWNER, key, batch)
    elif not DATABASE.is_file():
        parser.error("No saved comparison here. Start with queue.")

    # Check the whole selection before doing any work or showing a comparison.
    receipts = {}
    for key, batch in batches.items():
        receipt = queue.read(OWNER, key)
        digest = sha256(encode(batch).encode()).hexdigest()
        if (
            receipt is None
            or receipt["revision"] != queue.revision
            or receipt["inputSha256"] != digest
        ):
            raise SystemExit(
                f"Cannot match stock {key}. Check the original lengths, files and settings."
            )
        receipts[key] = receipt

    print("length boards purchased trimming method")
    action = args.action
    for key, batch in batches.items():
        receipt = receipts[key]
        if action in ("one", "work") and receipt["state"] == "pending":
            queue.work_approved(OWNER, key, queue.revision, batch)
            receipt = queue.read(OWNER, key)
            if action == "one":
                action = "show"
        if receipt["state"] == "pending":
            print(key, "pending")
        else:
            result = receipt["result"]
            print(
                key, result["boards"], result["purchased"],
                result["trimming"], result["method"],
            )


if __name__ == "__main__":
    main()
