"""Which requirement and which question of TDLS-AI v0.1 a field of the declaration answers.

Read from the schema's own descriptions (which name R numbers) and Part 4's table (which names the
requirement of each question). The most specific path wins. A field neither names, such as
schema_version, is cited as Part 7 cites the schema: by its $id and version.
"""
from . import SITE, STANDARD

SCHEMA_ID = "https://datalicensingstandard.org/schema/0.3.0/tdls-ai-vendor-declaration.schema.json"

# (path pattern, requirements, questions); "*" matches one array index.
MAP = [
    (("schema_version",), (), ()),
    (("declaration_id",), (), ()),
    (("delivery",), (1,), (2,)),
    (("accountable_person",), (), (14,)),
    (("declared_at",), (), (14,)),
    (("expires_at",), (7,), (9,)),
    (("components",), (1,), (1,)),
    (("components", "*", "rights_basis"), (2,), (3,)),
    (("components", "*", "rights_basis", "exclusion_mechanism"), (2,), (4,)),
    (("components", "*", "rights_basis", "exclusion_requests_last_12_months"), (2,), (4,)),
    (("components", "*", "contains_health_information"), (6,), (8,)),
    (("de_identification",), (3,), (5,)),
    (("attestation",), (4,), (6,)),
    (("attestation", "attester_relationships"), (4, 10), (6,)),
    (("attestation", "prior_engagements"), (4, 10), (6,)),
    (("evidence_package",), (5,), (7,)),
    (("health_data",), (6,), (8,)),
    (("financial_data",), (11,), (13,)),
    (("term",), (7,), (9,)),
    (("evaluation_use",), (8,), (10,)),
    (("deletion_propagation",), (9,), (11,)),
    (("relationship_disclosure",), (10,), (12,)),
    (("synthetic_data",), (1,), (15,)),
    (("synthetic_data", "generators", "*", "terms_reference"), (2,), (16,)),
    (("synthetic_data", "seed_data_reference"), (1, 2), (15, 16)),
    (("synthetic_data", "seed_held_personal_data"), (3,), (17,)),
    (("synthetic_data", "reproduction_of_seed_records"), (3,), (17,)),
    (("synthetic_data", "generated_from_benchmark_items"), (8,), (17,)),
    (("synthetic_data", "benchmarks_used"), (8,), (17,)),
    (("human_data",), (2,), (18,)),
    (("human_data", "intermediaries"), (10,), (18,)),
    (("sensor_records",), (1,), (19,)),
    (("sensor_records", "consent"), (2,), (20,)),
    (("sensor_records", "consent", "withdrawal_procedure"), (2, 9), (20, 11)),
    (("sensor_records", "private_space_permission"), (2,), (20,)),
    (("sensor_records", "de_identification"), (3,), (20,)),
    (("sensor_records", "physiological_signals"), (6,), (20,)),
    (("rl_environment",), (1,), (21,)),
    (("rl_environment", "build_digest"), (1, 5), (21,)),
    (("rl_environment", "task_count"), (1, 5), (21,)),
    (("rl_environment", "task_list_hash"), (1, 5), (21,)),
    (("rl_environment", "grader_version"), (5,), (21,)),
    (("rl_environment", "code_license"), (2,), (22,)),
    (("rl_environment", "contains_personal_data"), (3,), (22,)),
    (("rl_environment", "bought_through_marketplace"), (10,), (12,)),
    (("rl_environment", "benchmark_overlap"), (8,), (23,)),
    (("rl_environment", "held_out_separation"), (8,), (23,)),
    (("rl_environment", "sold_to_other_parties"), (8,), (23,)),
    (("rl_environment", "distribution_statement"), (8,), (23,)),
    (("rl_environment", "exclusivity_terms"), (8,), (23,)),
    (("rl_environment", "first_buyer_window_days"), (8,), (23,)),
    (("rl_environment", "traces_leave_buyer_systems"), (12,), (24,)),
    (("rl_environment", "hosted_traces"), (12,), (24,)),
    (("signature",), (5,), (7, 14)),
]


def _matches(pattern, path):
    if len(pattern) > len(path):
        return False
    return all(p == "*" and isinstance(x, int) or p == x for p, x in zip(pattern, path))


def lookup(path):
    """The requirements and questions for an instance path (a list of keys and indexes)."""
    best = None
    for pattern, reqs, qs in MAP:
        if _matches(pattern, path) and (best is None or len(pattern) > len(best[0])):
            best = (pattern, reqs, qs)
    if best is None:
        return (), ()
    return best[1], best[2]


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def cite(path):
    """One line: the citation in Part 7's form, then the page to read."""
    reqs, qs = lookup(path)
    if not reqs and not qs:
        return f"TDLS-AI schema 0.3.0, {SCHEMA_ID} · {SITE}/v0.1/annex-a/"
    parts = []
    if reqs:
        parts.append(f"{STANDARD} " + _and(f"R{r}" for r in reqs))
    else:
        parts.append(STANDARD)
    if qs:
        parts.append(("question " if len(qs) == 1 else "questions ") + _and(str(q) for q in qs))
    link = f"{SITE}/v0.1/r{reqs[0]}/" if reqs else f"{SITE}/v0.1/part-4/#q{qs[0]}"
    return ", ".join(parts) + " · " + link
