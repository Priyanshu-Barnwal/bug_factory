"""Bug Factory local web UI — a standalone operator dashboard.

Standard-library only (http.server + sqlite3); no new dependencies, and it makes
NO changes to the engine — it only launches runs (via `python -m pvs_bug_factory.main`)
and reads the logs/transcripts/knowledge the engine already writes.

    python3 -m pvs_bug_factory.webui.server        # then open http://127.0.0.1:8765
"""
