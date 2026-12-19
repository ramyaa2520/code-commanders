"""Use exact evidence membership, since matching numbers alone cannot validate a claim."""
import json


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate section")
    return result


def validate(content, choices):
    selected = json.loads(content, object_pairs_hook=_unique)
    if not isinstance(selected, dict) or selected.keys() != choices.keys():
        raise ValueError("Invalid sections")
    output = {}
    for name, allowed in choices.items():
        lines = selected[name]
        required = len(allowed) if name in ("executive_summary", "business_impact") else 2
        if (not isinstance(lines, list) or not required <= len(lines) <= len(allowed)
                or any(not isinstance(line, str) or line not in allowed for line in lines)
                or len(set(lines)) != len(lines)):
            raise ValueError("Unverified explanation")
        output[name] = " ".join(lines)
    return output
