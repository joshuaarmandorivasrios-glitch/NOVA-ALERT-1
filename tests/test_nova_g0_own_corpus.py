from nova_g0.own_corpus import (
    SCHEMA_VERSION, export_approved_jsonl, load_jsonl,
    split_by_scenario, validate_example,
)


def sample(**overrides):
    item = {
        "schema_version": SCHEMA_VERSION,
        "example_id": "nova-esg-0001",
        "collection": "nova_dialogues",
        "language": "es",
        "variety": "es-general",
        "task": "multi_turn_conversation",
        "messages": [
            {"role": "user", "content": "Necesito organizar mis tareas de esta semana."},
            {"role": "assistant", "content": "Podemos separarlas por prioridad y fecha límite."},
        ],
        "context": {"scenario_id": "organizacion_semanal_01", "turn_count": 2},
        "quality": {"review_status": "pending", "synthetic": True},
        "provenance": {
            "origin": "original_authored",
            "authoring_method": "human_and_ai_coauthored",
            "source_material": "none",
            "created_for": "NOVA",
            "license_review": "pending",
            "created_at": "2026-12-24T20:00:00Z",
        },
    }
    item.update(overrides)
    return item


def test_valid_original_synthetic_example():
    assert validate_example(sample()) is None


def test_rejects_missing_synthetic_flag():
    item = sample()
    item["quality"]["synthetic"] = False
    assert validate_example(item) == "synthetic_flag_required"


def test_rejects_external_source_material():
    item = sample()
    item["provenance"]["source_material"] = "copied_dataset"
    assert validate_example(item) == "external_source_material_not_allowed"


def test_rejects_contact_information():
    item = sample()
    item["messages"][0]["content"] = "Escríbeme a persona@example.com para coordinar."
    assert validate_example(item) == "possible_sensitive_content"


def test_rejects_mismatched_turn_count():
    item = sample()
    item["context"]["turn_count"] = 7
    assert validate_example(item) == "turn_count_mismatch"


def test_split_keeps_scenario_families_together():
    first = sample()
    second = sample(example_id="nova-esg-0002")
    second["context"]["scenario_id"] = first["context"]["scenario_id"]
    result = split_by_scenario([first, second], seed=1)
    locations = [name for name, items in result.items() if items]
    assert len(locations) == 1


def test_export_requires_editorial_and_rights_clearance(tmp_path):
    pending = sample()
    approved_pending_rights = sample(example_id="nova-esg-0002")
    approved_pending_rights["quality"]["review_status"] = "approved"
    approved = sample(example_id="nova-esg-0003")
    approved["quality"]["review_status"] = "approved"
    approved["provenance"]["license_review"] = "cleared"
    output = tmp_path / "ready.jsonl"
    count = export_approved_jsonl(
        [pending, approved_pending_rights, approved], output
    )
    assert count == 1
    loaded = load_jsonl(output)
    assert len(loaded["examples"]) == 1
    assert loaded["examples"][0]["example_id"] == "nova-esg-0003"


def test_jsonl_loader_reports_invalid_lines(tmp_path):
    path = tmp_path / "input.jsonl"
    path.write_text('{"broken":\n' + __import__("json").dumps(sample()) + "\n", encoding="utf-8")
    result = load_jsonl(path)
    assert len(result["examples"]) == 1
    assert result["rejected"] == [{"line": 1, "reason": "invalid_json"}]
