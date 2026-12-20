"""Tests for source-preserving structured spacecraft knowledge ingestion."""

from __future__ import annotations

import unittest

from backend.knowledge import KnowledgeValidationError, SpacecraftKnowledgeRegistry
from backend.spacecraft import synthetic_fleet_configs


class TestKnowledgeRegistry(unittest.TestCase):
    def test_synthetic_profile_facts_keep_generator_provenance(self) -> None:
        registry = SpacecraftKnowledgeRegistry.from_synthetic_configs(synthetic_fleet_configs())
        profile = registry.get_profile("ORBIT-SYNTH-01")
        self.assertIsNotNone(profile)
        assert profile is not None
        self.assertTrue(profile.is_synthetic)
        self.assertIn("EPS", profile.subsystem_ids)
        facts = registry.facts_for("ORBIT-SYNTH-01", "channel", "EPS-BUS-V")
        self.assertTrue(facts)
        self.assertEqual({fact.source_id for fact in facts}, {profile.sources[0].source_id})

    def test_structured_document_ingestion_retains_each_fact_source(self) -> None:
        registry = SpacecraftKnowledgeRegistry()
        profile = registry.ingest_structured_document(
            {
                "sources": [
                    {"id": "cfg-v1", "kind": "telemetry_schema", "reference": "local:telemetry.json"}
                ],
                "spacecraft": {"id": "TEST-01", "name": "Test Vehicle", "mission": "demo"},
                "subsystems": [{"id": "EPS", "description": "Configured subsystem", "source_id": "cfg-v1"}],
                "components": [{"id": "BAT-1", "subsystem_id": "EPS", "source_id": "cfg-v1"}],
                "channels": [{"id": "BUS-V", "subsystem_id": "EPS", "unit": "V", "source_id": "cfg-v1"}],
                "relationships": [{"id": "R-1", "from": "BAT-1", "to": "BUS-V", "source_id": "cfg-v1"}],
                "commands": [],
                "operational_modes": [],
                "operating_constraints": [],
                "fault_descriptions": [],
            }
        )
        self.assertEqual(profile.spacecraft_id, "TEST-01")
        self.assertFalse(profile.is_synthetic)
        relationship = registry.facts_for("TEST-01", "relationship", "R-1")
        self.assertEqual({fact.field for fact in relationship}, {"from", "to"})
        self.assertEqual({fact.source_id for fact in relationship}, {"cfg-v1"})
        self.assertTrue(registry.search("BUS-V"))

    def test_missing_or_unregistered_provenance_is_rejected(self) -> None:
        registry = SpacecraftKnowledgeRegistry()
        with self.assertRaises(KnowledgeValidationError):
            registry.ingest_structured_document({"spacecraft": {"id": "X"}, "channels": []})
        with self.assertRaises(KnowledgeValidationError):
            registry.ingest_structured_document(
                {
                    "sources": [{"id": "s", "kind": "operator_supplied", "reference": "local:x"}],
                    "spacecraft": {"id": "X"},
                    "channels": [{"id": "C", "source_id": "missing"}],
                }
            )


if __name__ == "__main__":
    unittest.main()
