import os

def take_snapshot(root: str) -> dict[str, int]:
    """Return the size in bytes of each regular file under root."""
    files = {}
    pending = [root]

    while pending:
        folder = pending.pop()

        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.is_dir(follow_symlinks=False):
                    pending.append(entry.path)
                elif entry.is_file(follow_symlinks=False):
                    relative_path = os.path.relpath(entry.path, root)
                    files[relative_path] = entry.stat(follow_symlinks=False).st_size

    return files