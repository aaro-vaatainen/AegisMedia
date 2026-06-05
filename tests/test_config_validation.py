from aegismedia.core.config_loader import load_config


def test_example_config_loads_and_collected_fields_are_justified():
    config = load_config("config/aegismedia.example.yaml")
    assert config.project.id == "aegismedia-dev"
    assert "post_image" in config.flows

    for flow in config.flows.values():
        for field_name, policy in flow.metadata_policy.fields.items():
            if policy.collect:
                assert policy.purpose, field_name
                assert policy.legal_basis, field_name
                assert policy.retention, field_name
                assert policy.encryption_scope, field_name
