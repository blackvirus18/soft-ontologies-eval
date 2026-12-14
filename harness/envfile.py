"""Read KEY=VALUE lines from a .env file into the environment (existing variables win).

Imported before the model client so the provider and key are picked up. The values are never printed.
"""
import os


def load(paths=(".env",)):
    for p in paths:
        if not os.path.exists(p):
            continue
        for line in open(p):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
