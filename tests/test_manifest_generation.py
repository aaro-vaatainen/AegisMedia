from aegismedia.core.config_loader import load_config
from aegismedia.privacy.manifest_generator import generate_ai_policy_prompt, generate_privacy_manifest


def test_privacy_manifest_includes_declared_fields():
    config = load_config("config/aegismedia.example.yaml")
    manifest = generate_privacy_manifest(config)
    fields = manifest["flows"]["post_image"]["fields"]
    assert "gps_exact" in fields
    assert fields["gps_exact"]["sensitivity"] == "high"
    assert fields["risk_score"]["automated_decision_impact"] is True


def test_ai_policy_prompt_uses_manifest_inventory():
    config = load_config("config/aegismedia.example.yaml")
    prompt = generate_ai_policy_prompt(config)
    assert "Do not invent data categories" in prompt
    assert "gps_exact" in prompt
