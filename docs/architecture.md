# Architecture

AegisMedia uses a core engine plus module registry.

`FlowEngine` receives a file and a configured flow, stores the original privately, runs modules in order, encrypts analysis output, creates cleaned WebP variants, writes audit events, and returns a structured result.

Modules implement a shared interface: `run(context) -> ModuleResult`. The context carries the media id, project id, flow id, user id, paths, request metadata, collected fields, findings, and current working file.

The MVP keeps storage and DB adapters small so PostgreSQL, S3-compatible storage, and worker queues can replace the local adapters without changing module code.
