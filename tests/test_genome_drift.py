"""Regression tests for atomic, fail-closed genome refreshes."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "genome_drift", ROOT / "tools" / "genome_drift.py"
)
genome_drift = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(genome_drift)


class GenomeDriftFixTests(unittest.TestCase):
    def _genome(self):
        pin = "a" * 40
        return {
            "genome_version": "0.2.24",
            "fetched_at": "2026-12-06",
            "cells": [
                {
                    "name": "verified-cell",
                    "repo": "https://github.com/example/verified-cell.git",
                    "pin": pin,
                    "integrity": genome_drift.integrity_of(pin),
                    "fetched_at": "2026-12-06",
                },
                {
                    "name": "unavailable-cell",
                    "repo": "https://github.com/example/unavailable-cell.git",
                    "pin": pin,
                    "integrity": genome_drift.integrity_of(pin),
                    "fetched_at": "2026-12-06",
                },
            ],
        }

    def test_partial_live_sweep_aborts_without_mutating_snapshot(self):
        genome = self._genome()
        before = json.dumps(genome, sort_keys=True)
        rows = [
            {"name": "verified-cell", "status": "drift", "live": "b" * 40},
            {"name": "unavailable-cell", "status": "error", "live": None},
        ]
        errors = [{"name": "unavailable-cell", "ref": "main", "error": "network unavailable"}]

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "swarm.json"
            original_bytes = (json.dumps(genome, indent=2) + "\n").encode()
            path.write_bytes(original_bytes)
            with patch.object(genome_drift, "GENOME", path), patch.object(
                genome_drift, "_sweep", return_value=(rows, errors)
            ), patch.object(genome_drift, "_emit") as emit:
                rc = genome_drift.cmd_fix(genome, token="synthetic-test-token")

            self.assertEqual(rc, genome_drift.EXIT_DRIFT)
            self.assertEqual(path.read_bytes(), original_bytes)
            self.assertEqual(json.dumps(genome, sort_keys=True), before)
            report = emit.call_args.args[0]
            self.assertFalse(report["written"])
            self.assertEqual(report["aborted"], "incomplete_live_snapshot")
            self.assertEqual(report["changed"], [])

    def test_complete_live_sweep_writes_verified_updates(self):
        genome = self._genome()
        new_pin = "c" * 40
        rows = [
            {"name": "verified-cell", "status": "drift", "live": new_pin},
            {"name": "unavailable-cell", "status": "fresh", "live": "a" * 40},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "swarm.json"
            path.write_text(json.dumps(genome), encoding="utf-8")
            with patch.object(genome_drift, "GENOME", path), patch.object(
                genome_drift, "_sweep", return_value=(rows, [])
            ), patch.object(genome_drift, "_emit"):
                rc = genome_drift.cmd_fix(genome, token=None)

            self.assertEqual(rc, genome_drift.EXIT_FRESH)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["cells"][0]["pin"], new_pin)
            self.assertEqual(
                saved["cells"][0]["integrity"],
                "sha256-" + hashlib.sha256(new_pin.encode("utf-8")).hexdigest(),
            )
            self.assertEqual(saved["genome_version"], "0.2.25")


if __name__ == "__main__":
    unittest.main(verbosity=2)
