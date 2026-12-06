"""Check the checkpoint files before first use.

    python scripts/verify_checkpoints.py

Both checkpoint hashes are pinned in wheat_app/inference_spec.json. A file whose SHA-256
differs is never unpickled.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wheat_app.config import load_config, load_spec  # noqa: E402
from wheat_app.models import CheckpointError, load_model  # noqa: E402


def main():
    spec, cfg = load_spec(), load_config()
    ok = True
    for key, path in [("four_class", cfg.four_class_checkpoint), ("yr19_severity", cfg.yr19_checkpoint)]:
        m = spec["models"][key]
        print(f"{key}: {path}")
        if path.is_file() and path.stat().st_size != m["checkpoint_bytes"]:
            print(f"  WARNING: {path.stat().st_size:,} bytes; the Drive file is {m['checkpoint_bytes']:,}. Re-download it.")
        try:
            lm = load_model(key, spec, path, m["checkpoint_sha256"])
            extra = f" temperature={lm.temperature:.4f} not_sure_below={lm.low_confidence_threshold}" if lm.low_confidence_threshold else ""
            print(f"  OK  run_id={lm.run_id} epoch={lm.best_epoch} input={lm.width}x{lm.height} pipeline={lm.pipeline}{extra}")
            for w in lm.warnings:
                print("  note:", w)
        except CheckpointError as exc:
            print(f"  NOT OK  {exc}")
            ok = False
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
