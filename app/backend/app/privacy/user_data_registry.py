"""PRIV-1 — the one list of where a learner's data lives.

Every table that carries a column pointing at a user is named here once, with
what happens to it. The export (``export.py``) and the erasure
(``deletion.py``) are both driven by this list and by nothing else, so a table
that is missing here is missing from both — which is why
``tests/privacy/test_registry_guard.py`` fails when a migration defines a table
with one of ``PERSON_COLUMNS`` that has no entry.

Policies
--------
``DELETE``     export the caller's rows; on erasure delete them.
``ANONYMISE``  export the caller's rows; on erasure keep the row and null the
               column that links it to the person (community content, reports,
               payment and subscription records).
``NOT_PERSONAL`` named for completeness; neither exported nor erased.

Staff columns (``STAFF_COLUMNS``: reviewed_by, created_by on admin tables, …)
record which operator did something. Account self-deletion is refused for
admins, instructors and mentors (see ``deletion.py``), so those columns never
point at an erasable account and are not listed per table.

Order matters only where a foreign key has no delete action: lower ``order``
is erased first. ``profiles`` is always last.
"""
from __future__ import annotations

from dataclasses import dataclass

DELETE = "delete"
ANONYMISE = "anonymise"
NOT_PERSONAL = "not_personal"

#: Shown wherever an erased learner's community content is rendered.
DELETED_USER_LABEL = "Deleted user"

#: Postgres function that erases English-writing history. Those tables carry
#: database-level append-only triggers (migration 205), so a plain DELETE is
#: refused even for the service role.
WRITING_RPC = "privacy_erase_writing_history"

#: A column with one of these names points at the person the row is about.
#: The registry guard requires an entry for every table that has one.
PERSON_COLUMNS: frozenset[str] = frozenset({
    "user_id", "author_id", "owner_id", "owner_user_id", "reporter_id",
    "requester_id", "partner_id", "mentee_id", "contributed_by",
    "user_a", "user_b", "anonymous_user_id", "permanent_user_id",
})

#: Operator columns: who reviewed, approved or authored platform content.
STAFF_COLUMNS: frozenset[str] = frozenset({
    "reviewed_by", "reviewer_id", "verified_by", "approved_by", "assigned_to",
    "locked_by", "updated_by", "moderator_id", "created_by", "actor_id",
    "uploaded_by", "admin_user_id", "resolved_by", "applied_by", "killed_by",
    "rejected_by", "added_by", "hidden_by", "last_reviewed_by", "attested_by",
    "decided_by", "projected_by", "published_by", "acknowledged_by",
    "frozen_by", "consumed_by", "instructor_id", "mentor_id",
    "triggered_by_user", "triggered_by_user_id", "requested_by",
})


@dataclass(frozen=True)
class Child:
    """A table with no user column, owned through a parent row's id."""

    table: str
    fk: str
    export: bool = True
    children: tuple["Child", ...] = ()
    #: (bucket column, path column) when each row owns a stored file; the
    #: erasure removes the file before the row.
    storage: tuple[str, str] | None = None


@dataclass(frozen=True)
class Entry:
    table: str
    columns: tuple[str, ...]
    policy: str
    area: str
    children: tuple[Child, ...] = ()
    erase_via: str | None = None
    order: int = 50
    export_drop: tuple[str, ...] = ()
    #: ANONYMISE only: other columns blanked with the user link, because they
    #: can carry contact details (a payment provider's raw webhook body).
    scrub: tuple[tuple[str, object], ...] = ()
    note: str = ""


#: Export file per area: ``<area>.json`` in the ZIP.
AREAS: dict[str, str] = {
    "profile": "Profile, preferences and consent record",
    "eligibility": "Eligibility results and saved or tracked recruitments",
    "study": "Study plan, tasks, sessions and progress",
    "attempts": "Mock and practice attempts with answers",
    "mistakes_revision": "Mistakes and revision items",
    "notes_flashcards": "Notes and flashcards",
    "community": "Community posts, replies, groups, channels and partners",
    "notifications": "Notifications, reminders and alert preferences",
    "ai": "AI chat history",
    "payments": "Subscriptions and payment records",
    "activity": "Activity and onboarding events",
}

REGISTRY: tuple[Entry, ...] = (
    Entry("profiles", ("id",), DELETE, "profile", order=1000),
    Entry("account_deletion_log", ("user_id",), NOT_PERSONAL, "profile", note="audit trail of the deletion itself: user id, timestamps and row counts; kept after erasure"),
    Entry("accountability_group_members", ("user_id",), DELETE, "community"),
    Entry("accountability_pairs", ("user_a", "user_b",), DELETE, "community"),
    Entry("accountability_partner_requests", ("requester_id", "partner_id",), DELETE, "community"),
    Entry("ai_conversations", ("user_id",), DELETE, "ai"),
    Entry("ai_jobs", ("user_id",), DELETE, "ai"),
    Entry("ai_messages", ("user_id",), DELETE, "ai", order=10),
    Entry("ai_review_queue", ("user_id",), DELETE, "ai"),
    Entry("anonymous_profile_merge_claims", ("anonymous_user_id",), DELETE, "profile"),
    Entry("aspirant_certifications", ("user_id",), DELETE, "profile"),
    Entry("aspirant_education", ("user_id",), DELETE, "profile"),
    Entry("aspirant_exam_attempts", ("user_id",), DELETE, "profile"),
    Entry("aspirant_exam_credentials", ("user_id",), DELETE, "profile"),
    Entry("aspirant_experience", ("user_id",), DELETE, "profile"),
    Entry("aspirant_languages", ("user_id",), DELETE, "profile"),
    Entry("aspirant_location", ("user_id",), DELETE, "profile"),
    Entry("aspirant_persona_snapshots", ("user_id",), DELETE, "profile"),
    Entry("aspirant_physical", ("user_id",), DELETE, "profile"),
    Entry("aspirant_preferences", ("user_id",), DELETE, "profile"),
    Entry("aspirant_recruitment_attempts", ("user_id",), DELETE, "eligibility"),
    Entry("aspirant_reservations", ("user_id",), DELETE, "profile"),
    Entry("blog_posts", ("author_id",), ANONYMISE, "community"),
    Entry("calc_gym_sessions", ("user_id",), DELETE, "attempts", children=(Child("calc_gym_session_items", "session_id"),)),
    Entry("chat_sessions", ("user_id",), DELETE, "ai"),
    Entry("community_channels", ("created_by",), ANONYMISE, "community"),
    Entry("community_replies", ("author_id",), ANONYMISE, "community"),
    Entry("community_reports", ("reporter_id",), ANONYMISE, "community"),
    Entry("community_resource_reports", ("reporter_id",), ANONYMISE, "community"),
    Entry("community_resource_votes", ("user_id",), DELETE, "community"),
    Entry("community_resources", ("contributed_by",), ANONYMISE, "community"),
    Entry("community_threads", ("author_id",), ANONYMISE, "community"),
    Entry("community_votes", ("user_id",), DELETE, "community"),
    Entry("content_access_requests", ("user_id",), DELETE, "community", export_drop=("requested_by", "requested_by_email", "approved_by")),
    Entry("current_affairs_attempts", ("user_id",), DELETE, "attempts", children=(Child("current_affairs_attempt_responses", "attempt_id"),)),
    Entry("current_affairs_retry_items", ("user_id",), DELETE, "attempts", order=10),
    Entry("descriptive_attempts", ("user_id",), DELETE, "attempts", children=(Child("descriptive_attempt_pages", "attempt_id", storage=("storage_bucket", "storage_path")),)),
    Entry("document_assets", ("owner_user_id",), DELETE, "profile"),
    Entry("eligibility_recompute_queue", ("user_id",), DELETE, "eligibility"),
    Entry("eligibility_results", ("user_id",), DELETE, "eligibility"),
    Entry("enrollments", ("user_id",), DELETE, "payments"),
    Entry("flashcard_decks", ("user_id",), DELETE, "notes_flashcards"),
    Entry("flashcard_reviews", ("user_id",), DELETE, "notes_flashcards", order=10),
    Entry("flashcards", ("user_id",), DELETE, "notes_flashcards", order=15),
    Entry("form_submissions", ("user_id",), DELETE, "profile"),
    Entry("forum_comment_upvotes", ("user_id",), DELETE, "community"),
    Entry("forum_comments", ("user_id",), ANONYMISE, "community"),
    Entry("forum_post_upvotes", ("user_id",), DELETE, "community"),
    Entry("forum_posts", ("user_id",), ANONYMISE, "community"),
    Entry("forum_reports", ("reporter_id",), ANONYMISE, "community"),
    Entry("forum_reputation", ("user_id",), DELETE, "community"),
    Entry("forum_saved_posts", ("user_id",), DELETE, "community"),
    Entry("funnel_events", ("user_id",), DELETE, "activity", order=10),
    Entry("funnel_sessions", ("user_id",), DELETE, "activity"),
    Entry("lesson_progress", ("user_id",), DELETE, "study"),
    Entry("library_ocr_jobs", ("user_id",), DELETE, "profile"),
    Entry("listing_outbound_clicks", ("user_id",), DELETE, "eligibility"),
    Entry("marketplace_orders", ("user_id",), ANONYMISE, "payments", scrub=(("metadata", {}),), note="financial record, kept for 8 years with the user link removed"),
    Entry("marketplace_refunds", ("user_id",), ANONYMISE, "payments", order=10, note="financial record, kept for 8 years with the user link removed"),
    Entry("mentor_bookings", ("user_id",), DELETE, "community"),
    Entry("mentor_session_feedback", ("mentee_id",), DELETE, "community"),
    Entry("mentor_verification", ("user_id",), DELETE, "profile"),
    Entry("mistake_entries", ("user_id",), DELETE, "mistakes_revision"),
    Entry("mock_attempt_events", ("user_id",), DELETE, "attempts"),
    Entry("mock_attempts", ("user_id",), DELETE, "attempts", children=(Child("mock_attempt_responses", "attempt_id"), Child("mock_attempt_summary", "attempt_id"), Child("mock_attempt_section_breakdown", "attempt_id"), Child("mock_attempt_topic_breakdown", "attempt_id"), Child("mock_attempt_response_classification", "attempt_id"), Child("mock_attempt_section_state", "attempt_id"), Child("mock_attempt_derivation_retry", "attempt_id", export=False), Child("mock_attempt_jobs", "attempt_id", export=False))),
    Entry("mock_correction_tasks", ("user_id",), DELETE, "attempts", order=10),
    Entry("mock_generated_blueprints", ("user_id",), DELETE, "attempts"),
    Entry("mock_mastery_shadow", ("user_id",), DELETE, "attempts"),
    Entry("mock_score_verification", ("user_id",), DELETE, "attempts"),
    Entry("mock_tests", ("user_id",), DELETE, "attempts", order=10),
    Entry("moderation_items", ("reporter_id",), ANONYMISE, "community"),
    Entry("notification_alerts", ("user_id",), DELETE, "notifications"),
    Entry("notification_group_state", ("user_id",), DELETE, "notifications"),
    Entry("notification_preferences", ("user_id",), DELETE, "notifications"),
    Entry("onboarding_answers", ("user_id",), DELETE, "profile", order=10),
    Entry("onboarding_session_answers", ("user_id",), DELETE, "profile", order=10),
    Entry("onboarding_sessions", ("user_id",), DELETE, "profile", order=15),
    Entry("partner_match_preferences", ("user_id",), DELETE, "community"),  # SOCIAL-FIX-1
    Entry("partner_rematch_blocks", ("user_a", "user_b",), DELETE, "community"),
    Entry("payment_history", ("user_id",), ANONYMISE, "payments", scrub=(("raw_event", None),), note="financial record, kept for 8 years with the user link removed"),
    Entry("persona_question_answers", ("user_id",), DELETE, "profile"),
    Entry("persona_question_dismissals", ("user_id",), DELETE, "profile"),
    Entry("persona_recompute_queue", ("user_id",), DELETE, "profile"),
    Entry("personal_notes", ("user_id",), DELETE, "notes_flashcards"),
    Entry("plan_usage", ("user_id",), DELETE, "study"),
    Entry("product_events", ("user_id",), DELETE, "activity", note="ANALYTICS-1 product events: event name, time and a small props object; no text or contact details"),
    Entry("profile_merge_audit", ("anonymous_user_id", "permanent_user_id",), DELETE, "profile"),
    Entry("quant_performance_signals", ("user_id",), DELETE, "attempts"),
    Entry("reminders", ("user_id",), DELETE, "notifications"),
    Entry("report_exports", ("user_id",), DELETE, "study"),
    Entry("reviews", ("user_id",), ANONYMISE, "community"),
    Entry("revision_items", ("user_id",), DELETE, "mistakes_revision"),
    Entry("social_session_attendance", ("user_id",), DELETE, "community"),
    Entry("study_adaptation_events", ("user_id",), DELETE, "study", order=20),
    Entry("study_behavior_daily_snapshots", ("user_id",), DELETE, "study"),
    Entry("study_behavior_source_breakdown", ("user_id",), DELETE, "study"),
    Entry("study_cohort_memberships", ("user_id",), DELETE, "community"),
    Entry("study_comparison_settings", ("user_id",), DELETE, "profile"),
    Entry("study_exam_daily_snapshots", ("user_id",), DELETE, "study"),
    Entry("study_group_members", ("user_id",), DELETE, "community"),
    Entry("study_groups", ("created_by",), ANONYMISE, "community"),
    Entry("study_leaderboard_entries", ("user_id",), DELETE, "community"),
    Entry("study_nudge_dismissals", ("user_id",), DELETE, "study"),
    Entry("study_plan_versions", ("user_id",), DELETE, "study", order=20),
    Entry("study_plans", ("user_id",), DELETE, "study", order=40),
    Entry("study_report_cards", ("user_id",), DELETE, "study", order=20),
    Entry("study_sessions", ("user_id",), DELETE, "study", order=20),
    Entry("study_tasks", ("user_id",), DELETE, "study", order=30),
    Entry("subject_mastery_snapshots", ("user_id",), DELETE, "study", note="read by app code; no migration defines it, so a missing table is skipped"),
    Entry("support_content_access", ("user_id",), DELETE, "community", export_drop=("actor_id", "actor_email")),
    Entry("tracked_recruitments", ("user_id",), DELETE, "eligibility"),
    Entry("trap_drill_mastery_shadow", ("user_id",), DELETE, "attempts"),
    Entry("trial_claims", ("user_id",), ANONYMISE, "payments", export_drop=("phone_hash",), note="kept so one phone number cannot claim a second free trial; only a keyed hash of the number is stored"),
    Entry("user_events", ("user_id",), DELETE, "activity"),
    Entry("user_exam_calibration", ("user_id",), DELETE, "profile"),
    Entry("user_exam_electives", ("user_id",), DELETE, "profile"),
    Entry("user_exam_goals", ("user_id",), DELETE, "profile"),
    Entry("user_recruitment_applications", ("user_id",), DELETE, "eligibility"),
    Entry("user_recruitment_feedback", ("user_id",), DELETE, "eligibility"),
    Entry("user_signal_events", ("user_id",), DELETE, "activity"),
    Entry("user_study_plan_preferences", ("user_id",), DELETE, "profile"),
    Entry("user_subscriptions", ("user_id",), ANONYMISE, "payments", note="financial record, kept for 8 years with the user link removed"),
    Entry("user_topic_error_patterns", ("user_id",), DELETE, "study"),
    Entry("user_topic_mastery", ("user_id",), DELETE, "study"),
    Entry("user_topic_mastery_audit", ("user_id",), DELETE, "study", order=10),
    Entry("user_topic_mastery_evidence", ("user_id",), DELETE, "study", erase_via=WRITING_RPC),
    Entry("user_topic_self_assessment", ("user_id",), DELETE, "study"),
    Entry("user_topic_self_marks", ("user_id",), DELETE, "study"),
    Entry("user_trap_drill_attempts", ("user_id",), DELETE, "attempts"),
    Entry("weekly_reviews", ("user_id",), DELETE, "study"),
    Entry("writing_mastery_outbox", ("user_id",), DELETE, "attempts", erase_via=WRITING_RPC),
    Entry("writing_mastery_shadow", ("user_id",), DELETE, "attempts", erase_via=WRITING_RPC),
    Entry("writing_sessions", ("user_id",), DELETE, "attempts", children=(Child("writing_session_units", "session_id", children=(Child("writing_unit_versions", "unit_id", children=(Child("writing_evaluations", "unit_version_id"),)),)), Child("writing_session_checks", "session_id")), erase_via=WRITING_RPC),
)


def by_table() -> dict[str, Entry]:
    return {e.table: e for e in REGISTRY}


def erasure_order() -> list[Entry]:
    return sorted(REGISTRY, key=lambda e: (e.order, e.table))


def _walk(children: tuple[Child, ...]):
    for child in children:
        yield child
        yield from _walk(child.children)


def all_tables() -> set[str]:
    """Every table the registry touches, children included."""
    names = set()
    for entry in REGISTRY:
        names.add(entry.table)
        names.update(c.table for c in _walk(entry.children))
    return names


#: Tables the app reads that no migration defines. Registered so they are
#: exported and erased where they exist; the guard does not expect to find
#: them in the migrations.
CODE_ONLY_TABLES: frozenset[str] = frozenset({"subject_mastery_snapshots"})


def guard_problems(scan: dict[str, dict[str, str]]) -> list[str]:
    """What is wrong between the registry and a migration scan
    (``migration_scan.scan_migrations``). Empty list = in step.

    * a migration-defined table with a person column and no registry entry;
    * a person column on a registered table that the entry does not name;
    * a registry entry naming a table or column no migration defines.
    """
    problems: list[str] = []
    entries = by_table()
    for table, columns in sorted(scan.items()):
        person = sorted(set(columns) & PERSON_COLUMNS)
        if not person:
            continue
        entry = entries.get(table)
        if entry is None:
            problems.append(
                f"{table} ({columns[person[0]]}) has {', '.join(person)} but is not in "
                "app/privacy/user_data_registry.py — add an Entry so it is exported and erased"
            )
            continue
        if entry.policy == NOT_PERSONAL:
            continue
        missed = [c for c in person if c not in entry.columns and c not in entry.export_drop]
        if missed:
            problems.append(f"{table}: person column(s) {', '.join(missed)} not named in its registry entry")
    for entry in REGISTRY:
        if entry.table in CODE_ONLY_TABLES:
            continue
        if entry.table not in scan:
            problems.append(f"registry entry {entry.table} matches no migration-defined table")
            continue
        for column in entry.columns:
            if column not in scan[entry.table]:
                problems.append(f"registry entry {entry.table}.{column} matches no migration-defined column")
        for child in _walk(entry.children):
            if child.table not in scan or child.fk not in scan[child.table]:
                problems.append(f"registry child {child.table}.{child.fk} matches no migration-defined column")
    return problems


def guard_problems_for_new_tables(scan: dict[str, dict[str, str]]) -> list[str]:
    """Only the "unregistered user table" half of ``guard_problems`` — for a
    scan that does not hold the whole schema."""
    return [p for p in guard_problems(scan) if " but is not in " in p]
