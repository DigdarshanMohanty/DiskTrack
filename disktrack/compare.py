def compare_files(before: dict[str, int], after: dict[str, int]):
    changes = []

    for path in sorted(before.keys() | after.keys()):
        if path not in before:
            changes.append(("added", after[path], path))
        elif path not in after:
            changes.append(("removed", -before[path], path))
        else:
            delta = after[path] - before[path]
            if delta > 0:
                changes.append(("grew", delta, path))
            elif delta < 0:
                changes.append(("shrank", delta, path))

    return changes