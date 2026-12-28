"""Day 66, problem 5: when Streams+Tasks still win.

A dynamic table is one declarative SELECT with a freshness
contract. That covers the transform-and-keep-fresh job
completely - and nothing procedural. It cannot branch on a
quality check and hold a publish (Day 65's DAG), apply
custom MERGE semantics like SCD2 effective-dating rules you
wrote yourself, fire an alert or a call as a side effect,
or run several statements in an order you control.

Modelled requirement list for one pipeline: declarative
transform, freshness contract, quality gate that can hold
publish, custom merge logic, alert side effect. Dynamic
table alone covers 2 of 5; Streams+Tasks covers 5 of 5 at
the price of 5 objects to babysit (problem 1). The usual
answer is the hybrid: dynamic table for the transform and
its freshness, one task downstream for the gate and the
alert - 2 objects, 5 of 5 covered. Declarative where the
job is a query; procedural where the job is a decision.
"""
from problem_01_target_lag_contract import plumbing_objects

REQUIREMENTS = [
    "declarative_transform",
    "freshness_contract",
    "quality_gate_holds_publish",
    "custom_merge_logic",
    "alert_side_effect",
]

# Which requirements each approach covers, modelled.
COVERAGE = {
    "DYNAMIC_TABLE": {"declarative_transform",
                      "freshness_contract"},
    "STREAMS_TASKS_DAG": set(REQUIREMENTS),
    # Dynamic table for the transform; a task for the gate,
    # the custom step and the alert.
    "HYBRID": set(REQUIREMENTS),
}

HYBRID_OBJECTS = 2   # dynamic table + one task


def coverage(approach):
    """(requirements covered, requirements total)."""
    return len(COVERAGE[approach]), len(REQUIREMENTS)


def objects(approach):
    """Objects to babysit; hybrid is DT + one task."""
    if approach == "HYBRID":
        return HYBRID_OBJECTS
    return plumbing_objects(approach)
