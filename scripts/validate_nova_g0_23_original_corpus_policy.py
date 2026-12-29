"""Validador fail-closed de la política del corpus original de NOVA G0.23."""
from __future__ import annotations
import argparse, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "data/own_data/policy/nova_original_corpus_policy.json"
SCHEMA = "nova-original-corpus-policy-v1"
REQUIRED_PROVENANCE = {
    "record_id", "content_origin", "creation_method", "human_editor",
    "created_at", "language_variant", "topic", "task_family",
    "source_references", "similarity_review", "privacy_review",
    "editorial_review", "rights_review", "training_eligibility",
}
ALLOWED_ORIGINS = {"human_authored_original", "ai_assisted_original_human_reviewed", "ai_assisted_original_pending_human_review"}
PROHIBITED_ORIGINS = {"private_conversation_import", "unknown_source", "copied_third_party_text", "unverified_dataset"}

def validate_policy(path: str | Path = DEFAULT) -> dict:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("La política debe ser JSON UTF-8 válido.") from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("Schema de política incompatible.")
    if data.get("status") != "internal_draft":
        raise ValueError("La política debe permanecer como borrador interno.")
    sources = data.get("source_policy")
    if not isinstance(sources, dict):
        raise ValueError("Falta source_policy.")
    expected_sources = {
        "primary": "original_content_created_for_nova",
        "external_datasets": "optional_isolated_not_required_for_core_training",
        "private_conversations": "prohibited_without_explicit_record_specific_authorization",
        "third_party_text": "excluded_unless_source_rights_and_license_are_verified",
        "code_dependencies": "tracked_separately_in_third_party_notices",
    }
    if any(sources.get(k) != v for k, v in expected_sources.items()):
        raise ValueError("La política de fuentes no cumple el principio original-first.")
    fields = data.get("provenance_required")
    if not isinstance(fields, list) or set(fields) != REQUIRED_PROVENANCE or len(fields) != len(REQUIRED_PROVENANCE):
        raise ValueError("El contrato de procedencia está incompleto o contiene campos duplicados.")
    if set(data.get("allowed_content_origins", [])) != ALLOWED_ORIGINS:
        raise ValueError("Orígenes permitidos inválidos.")
    if set(data.get("prohibited_content_origins", [])) != PROHIBITED_ORIGINS:
        raise ValueError("Orígenes prohibidos inválidos.")
    gates = data.get("review_gates")
    expected_gates = {
        "editorial_review": "pending", "rights_review": "pending",
        "privacy_review": "required", "semantic_quality_review": "required",
        "training_requires_all_reviews_approved": True, "no_automatic_approval": True,
    }
    if not isinstance(gates, dict) or any(gates.get(k) != v for k, v in expected_gates.items()):
        raise ValueError("Las puertas de revisión deben permanecer fail-closed.")
    licensing = data.get("licensing")
    expected_licensing = {
        "intended_model": "proprietary_nova_terms_for_nova_owned_material",
        "current_status": "draft_not_granted",
        "legal_review": "deferred_until_public_release_or_commercial_agreement",
        "third_party_obligations": "remain_in_force_and_must_be_attributed_or_excluded",
        "ai_assistance": "record_assistance_and_human_contribution; do_not_claim_exclusive_copyright_automatically",
    }
    if not isinstance(licensing, dict) or any(licensing.get(k) != v for k, v in expected_licensing.items()):
        raise ValueError("La política de licencia no puede declarar derechos concedidos ni borrar derechos de terceros.")
    training = data.get("training")
    expected_training = {"enabled": False, "eligible_records": 0, "approved_records": 0, "started": False,
                         "approved_data_only": True, "validation_and_test_separated": True}
    if not isinstance(training, dict) or any(training.get(k) != v for k, v in expected_training.items()):
        raise ValueError("El entrenamiento debe permanecer deshabilitado y sin registros aprobados.")
    public = data.get("public_release")
    if not isinstance(public, dict) or public.get("separate_public_edition") is not True or public.get("public_release_requires_security_privacy_license_and_quality_review") is not True:
        raise ValueError("La edición pública debe permanecer separada y sujeta a revisión.")
    return {
        "schema": SCHEMA, "status": data["status"],
        "provenance_fields": len(REQUIRED_PROVENANCE),
        "allowed_origins": sorted(ALLOWED_ORIGINS),
        "prohibited_origins": sorted(PROHIBITED_ORIGINS),
        "external_datasets_required": False,
        "private_conversations_allowed_by_default": False,
        "editorial_review": gates["editorial_review"],
        "rights_review": gates["rights_review"],
        "training_enabled": training["enabled"],
        "training_eligible_records": training["eligible_records"],
        "public_edition_separate": public["separate_public_edition"],
    }

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", default=str(DEFAULT))
    args = parser.parse_args()
    report = validate_policy(args.policy)
    print("NOVA G0.23 — POLÍTICA ORIGINAL-FIRST")
    print(f"Procedencia obligatoria: {report['provenance_fields']} campos")
    print(f"Orígenes permitidos: {len(report['allowed_origins'])}")
    print(f"Orígenes prohibidos: {len(report['prohibited_origins'])}")
    print("DATASETS EXTERNOS: NO REQUERIDOS | CONVERSACIONES PRIVADAS: BLOQUEADAS POR DEFECTO")
    print("REVISIÓN EDITORIAL: PENDIENTE | DERECHOS: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")

if __name__ == "__main__":
    main()
