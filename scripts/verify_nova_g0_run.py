"""Verifica los artefactos y la entrada de una ejecución preparada de Nova."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from nova_g0.reproducibility import verify_run_manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="directorio de una ejecución preparada")
    parser.add_argument("--input-manifest", help="manifiesto original para verificar también su hash")
    args = parser.parse_args()
    result = verify_run_manifest(args.output, args.input_manifest)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
