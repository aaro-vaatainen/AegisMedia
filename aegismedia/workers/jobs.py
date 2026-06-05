from __future__ import annotations


def process_media_job(*_args: object, **_kwargs: object) -> None:
    raise NotImplementedError("Async worker jobs are planned; MVP processes synchronously.")
