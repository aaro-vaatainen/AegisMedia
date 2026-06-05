# Privacy Manifest

Privacy artifacts are generated from flow config:

```powershell
aegismedia manifest generate --config config/aegismedia.example.yaml
```

Generated files:

- `privacy_manifest.json`
- `privacy_summary.md`
- `privacy_data_inventory.csv`
- `ai_privacy_policy_prompt.md`
- `retention_report.md`

The generator does not invent categories. It emits only fields explicitly declared in `metadata_policy.fields`.
