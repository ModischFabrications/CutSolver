# Which board length should I buy?

The shop sells 1000, 1200 and 1500 mm boards. You want the two 500 mm
and four 200 mm parts in [the small fixture](../../tests/res/in/testjob_s.json),
with a 2 mm cut width. How much stock would you buy if you chose just one size?

Putting all three lengths in one `Job` lets the solver mix sizes. Give each
size its own job to compare the alternatives. Try this from the CutSolver
root in its Python environment. You can leave the API server off.

```bash
python - <<'PY'
import json
from pathlib import Path

from app.solver.data.Job import Job
from app.solver.solver import solve

order = json.loads(Path("tests/res/in/testjob_s.json").read_text())
print("length boards purchased trimming method")
for length in (1000, 1200, 1500):
    order["stocks"] = [{"length": length}]
    result = solve(Job.model_validate(order))
    boards = len(result.layout)
    print(length, boards, length * boards, result.trimmings(), result.solver_type.value)
PY
```

```text
length boards purchased trimming method
1000 2 2000 188 bruteforce
1200 2 2400 588 bruteforce
1500 2 3000 1188 bruteforce
```

Two 1000 mm boards use the least material here. Each fits 500 + 200 + 200 mm,
leaving 94 mm after three cuts. The trimming column adds up the offcuts and
excludes sawdust. The shortest board can also cost you more material. Try four
599 mm parts with the same cut width. A 1200 mm board holds two parts with
one cut, so you buy 2400 mm in total instead of 4000 mm.

## Save a longer comparison

If you have enough sizes or cut lists that losing progress would hurt, you
can save each answer to SQLite. This optional example uses the local worker
from [Primitive's Python example](https://github.com/primitivesystemsdev/examples/releases/tag/fastapi-cartons-23308fa4).
Download `fastapi-cartons.zip` from that release and review the queue code
and license. Only three files from the archive are used.

In Bash or Zsh on macOS or Linux, set `zip` to your download. Pick a new
private directory on local disk for each comparison.

```sh
zip="$HOME/Downloads/fastapi-cartons.zip"
run="$HOME/board-comparison"
digest=49de43a68b84f588ff4752f86576e6224f2b159c821a1965039e978f68c43558
printf '%s  %s\n' "$digest" "$zip" | shasum -a 256 -c - &&
  mkdir -m 700 "$run" &&
  mkdir "$run/stock_sweep" &&
  unzip -j "$zip" fastapi-cartons/LICENSE fastapi-cartons/report_jobs/{__init__,jobs}.py -d "$run/stock_sweep" &&
  cp docs/stock-sweep/{calculation,__main__}.py "$run/stock_sweep/"
```

After setup succeeds, define this helper in the same terminal. Queue all
three sizes and stop after one solve.

```sh
compare_boards() {
  PYTHONPATH="${run:?}" python -B -m stock_sweep "$1" tests/res/in/testjob_s.json 1000 1200 1500
}
compare_boards queue && compare_boards one
```

```text
length boards purchased trimming method
1000 2 2000 188 bruteforce
1200 pending
1500 pending
```

You can close the terminal. To resume, return to the same checkout and
Python environment. Set `run` to your original directory and define the same
helper again. Check the saved answer, then finish the remaining sizes.

```sh
compare_boards show && compare_boards work
```

The final table should match the first example. Repeating `work` reuses all
saved answers. Run one worker at a time. An interrupted solve can run again
until its result is saved. Use `show` to see which sizes remain pending.

For another cut list, start in a fresh directory and change the filename
and lengths in the helper. Use a job with one unlimited stock size. Each
option replaces that stock, including its name. Check the method column on
larger jobs. FFD is a heuristic.

The SQLite file holds your cut list and results in plain text. Each encoded
job including lengths and settings must fit in 64 KiB. Keep the original
inputs, lengths in order, settings and code throughout the run. The worker
checks the inputs, solver version, settings and `calculation.py`. Edits to
imported code or dependencies can still change a result. If setup or queueing
fails partway, keep the directory and start a fresh comparison elsewhere.
