"""One unlimited stock length per solve. Never mix sizes within a layout."""

from app.solver.data.Job import Job
from app.solver.solver import solve


def calculate(batch):
    result = solve(Job.model_validate(batch["job"]))
    return {
        "boards": len(result.layout),
        "purchased": sum(entry.stock.length for entry in result.layout),
        "trimming": result.trimmings(),
        "method": result.solver_type.value,
    }
