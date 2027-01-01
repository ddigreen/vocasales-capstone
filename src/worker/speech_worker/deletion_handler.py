"""Deletion Handler: removes all content of one call and keeps a content-free audit entry (FR-18)."""

from __future__ import annotations


def delete_call_content(conn, storage, call_id) -> None:
    """Runs inside the caller's transaction. The audio goes first: if the database step fails, the job
    is retried and removing a missing file again is harmless."""
    call = conn.execute("SELECT audio_key FROM calls WHERE call_id = %s FOR UPDATE", (call_id,)).fetchone()
    if call["audio_key"]:
        storage.delete(call["audio_key"])
    # Segments, findings, evidence and review events are removed by ON DELETE CASCADE.
    conn.execute("DELETE FROM transcripts WHERE call_id = %s", (call_id,))
    conn.execute("UPDATE calls SET audio_key = NULL, waveform = NULL, recording_id = 'deleted-' || call_id, "
                 "consent_ref = 'deleted', deleted_at = coalesce(deleted_at, now()) WHERE call_id = %s", (call_id,))
    conn.execute("UPDATE jobs SET error = NULL WHERE call_id = %s", (call_id,))
    conn.execute(
        "INSERT INTO audit_log (team_id, action, entity, entity_id) "
        "SELECT d.team_id, 'call.content_deleted', 'call', c.call_id::text "
        "FROM calls c JOIN deals d USING (deal_id) WHERE c.call_id = %s", (call_id,))
