import copy

from nova_g0.corpus_quality import evaluate_examples


def example(example_id, messages):
    return {"example_id": example_id, "messages": messages}


def test_flags_dialogue_ending_with_user():
    report = evaluate_examples([
        example("case-001", [
            {"role": "user", "content": "¿Puedes ayudarme?"},
        ])
    ])
    assert report["findings_by_code"]["incomplete_final_turn"] == 1


def test_flags_very_short_assistant_response_as_information():
    report = evaluate_examples([
        example("case-002", [
            {"role": "user", "content": "¿Listo?"},
            {"role": "assistant", "content": "Sí."},
        ])
    ])
    finding = next(x for x in report["findings"] if x["code"] == "very_short_assistant_response")
    assert finding["severity"] == "info"


def test_flags_repeated_assistant_message():
    report = evaluate_examples([
        example("case-003", [
            {"role": "assistant", "content": "Puedo ayudarte con eso."},
            {"role": "user", "content": "¿Seguro?"},
            {"role": "assistant", "content": "Puedo ayudarte con eso."},
        ])
    ])
    assert report["findings_by_code"]["repeated_assistant_message"] == 1


def test_flags_assistant_messages_without_training_target():
    report = evaluate_examples([
        example("case-004", [
            {"role": "assistant", "content": "Respuesta de contexto.", "train_target": False},
        ])
    ])
    assert report["findings_by_code"]["no_trainable_assistant_target"] == 1


def test_flags_near_duplicate_dialogues():
    report = evaluate_examples([
        example("case-005", [
            {"role": "user", "content": "Explícame qué es la memoria RAM."},
            {"role": "assistant", "content": "La memoria RAM guarda temporalmente datos que usa el equipo."},
        ]),
        example("case-006", [
            {"role": "user", "content": "Explícame qué es la memoria RAM!"},
            {"role": "assistant", "content": "La memoria RAM guarda temporalmente datos que usa el equipo."},
        ]),
    ])
    assert report["findings_by_code"]["near_duplicate_examples"] == 1


def test_does_not_mutate_examples():
    items = [
        example("case-007", [
            {"role": "user", "content": "Ayuda."},
            {"role": "assistant", "content": "Claro, dime qué necesitas."},
        ])
    ]
    before = copy.deepcopy(items)
    evaluate_examples(items)
    assert items == before


def test_threshold_validation():
    try:
        evaluate_examples([], near_duplicate_threshold=0)
    except ValueError:
        pass
    else:
        raise AssertionError("Debe rechazar un umbral fuera de rango")


def test_empty_report_is_well_formed():
    report = evaluate_examples([])
    assert report["examples_evaluated"] == 0
    assert report["findings_count"] == 0
    assert report["findings"] == []
