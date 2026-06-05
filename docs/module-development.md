# Module Development

Add a module by subclassing `BaseModule`, setting `name`, `module_type`, `supported_file_types`, and implementing `run(context)`.

Modules must only store metadata through `context.collect_field(name, value, module_name)`. If the field is not declared in flow config, the value is not stored.

Return a `ModuleResult` with findings, extracted fields, risk delta, public/internal reasons, artifacts, and privacy field names.

Register the module in `build_default_registry()`.
