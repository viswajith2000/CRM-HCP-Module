"""LangGraph agent tools for HCP sales-related activities.

Six tools are exposed to the agent (assignment requires a minimum of five,
including Log Interaction and Edit Interaction):

1. search_hcps            - find HCP profiles by name / specialty / city
2. log_interaction        - REQUIRED: capture a new HCP interaction
3. edit_interaction       - REQUIRED: modify an already-logged interaction
4. get_interaction_history- retrieve recent interactions for an HCP
5. schedule_follow_up     - create a follow-up reminder for an HCP
6. get_crm_stats          - quick analytics over logged interactions
"""
from datetime import date, timedelta, datetime

from langchain_core.tools import tool
from sqlalchemy import func, or_

from ..database import SessionLocal
from ..models import HCP, Interaction, FollowUp

VALID_TYPES = {"Meeting", "Call", "Email", "Conference", "Virtual"}
VALID_SENTIMENTS = {"Positive", "Neutral", "Negative"}


def _parse_date(value: str) -> date:
    """Parse an ISO date string; also accepts 'today', 'yesterday', 'tomorrow'."""
    value = (value or "").strip().lower()
    if value in ("", "today"):
        return date.today()
    if value == "yesterday":
        return date.today() - timedelta(days=1)
    if value == "tomorrow":
        return date.today() + timedelta(days=1)
    if value.startswith("next week"):
        return date.today() + timedelta(days=7)
    return datetime.strptime(value[:10], "%Y-%m-%d").date()


def _find_hcp(db, hcp_name: str) -> HCP | None:
    """Find an HCP by (partial, case-insensitive) name."""
    needle = f"%{hcp_name.strip().lstrip('Dr.').lstrip('dr.').strip()}%"
    return (
        db.query(HCP)
        .filter(or_(HCP.name.ilike(needle), HCP.name.ilike(f"%{hcp_name.strip()}%")))
        .first()
    )


def _interaction_line(i: Interaction) -> str:
    return (
        f"[ID {i.id}] {i.interaction_date} | {i.interaction_type} with {i.hcp.name} | "
        f"products: {i.products_discussed or '-'} | sentiment: {i.sentiment} | "
        f"notes: {(i.notes or '-')[:200]}"
    )


@tool
def search_hcps(query: str) -> str:
    """Search for healthcare professionals (HCPs) by name, specialty, hospital or city.
    Use this to find a doctor's profile or to check whether an HCP exists before logging.

    Args:
        query: Name, specialty, hospital or city to search for (e.g. 'Menon' or 'Cardiology').
    """
    db = SessionLocal()
    try:
        needle = f"%{query.strip()}%"
        rows = (
            db.query(HCP)
            .filter(
                or_(
                    HCP.name.ilike(needle),
                    HCP.specialty.ilike(needle),
                    HCP.hospital.ilike(needle),
                    HCP.city.ilike(needle),
                )
            )
            .limit(10)
            .all()
        )
        if not rows:
            return f"No HCPs found matching '{query}'. You can list all HCPs by searching for a broader term."
        return "\n".join(
            f"[ID {h.id}] {h.name} — {h.specialty}, {h.hospital}, {h.city}" for h in rows
        )
    finally:
        db.close()


@tool
def log_interaction(
    hcp_name: str,
    interaction_type: str = "Meeting",
    interaction_date: str = "today",
    products_discussed: str = "",
    notes: str = "",
    sentiment: str = "Neutral",
    samples_provided: str = "",
    follow_up_required: str = "false",
) -> str:
    """Log a new interaction with a healthcare professional. Use this when the rep
    describes a meeting, call, email or visit that should be recorded in the CRM.
    Extract every detail the rep mentioned (products, samples, sentiment, follow-up).

    Args:
        hcp_name: Name of the HCP, e.g. 'Dr. Asha Menon'.
        interaction_type: One of Meeting, Call, Email, Conference, Virtual.
        interaction_date: Date of interaction as YYYY-MM-DD, or 'today'/'yesterday'.
        products_discussed: Comma-separated product names discussed.
        notes: Detailed notes about what was discussed.
        sentiment: HCP's sentiment: Positive, Neutral or Negative.
        samples_provided: Any product samples given to the HCP.
        follow_up_required: 'true' if the rep must follow up with this HCP, else 'false'.
    """
    db = SessionLocal()
    try:
        hcp = _find_hcp(db, hcp_name)
        if not hcp:
            return (
                f"ERROR: No HCP named '{hcp_name}' exists in the CRM. "
                "Use search_hcps to find the correct name, or ask the rep to confirm."
            )
        itype = interaction_type.strip().title()
        if itype not in VALID_TYPES:
            itype = "Meeting"
        senti = sentiment.strip().title()
        if senti not in VALID_SENTIMENTS:
            senti = "Neutral"
        try:
            idate = _parse_date(interaction_date)
        except ValueError:
            idate = date.today()

        needs_follow_up = str(follow_up_required).strip().lower() in ("true", "yes", "1")
        row = Interaction(
            hcp_id=hcp.id,
            interaction_type=itype,
            interaction_date=idate,
            products_discussed=products_discussed.strip(),
            notes=notes.strip(),
            sentiment=senti,
            samples_provided=samples_provided.strip(),
            follow_up_required=needs_follow_up,
            logged_via="chat",
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return (
            f"SUCCESS: Interaction logged with ID {row.id} — {itype} with {hcp.name} on {idate}. "
            f"Products: {products_discussed or 'none'}. Sentiment: {senti}. "
            f"Follow-up required: {'yes' if needs_follow_up else 'no'}."
        )
    finally:
        db.close()


@tool
def edit_interaction(
    interaction_id: str,
    interaction_type: str = "",
    interaction_date: str = "",
    products_discussed: str = "",
    notes: str = "",
    sentiment: str = "",
    samples_provided: str = "",
    follow_up_required: str = "",
) -> str:
    """Edit / update an interaction that was already logged. Only the fields the rep
    wants to change need to be provided; leave the rest empty.
    If you don't know the interaction ID, first call get_interaction_history.

    Args:
        interaction_id: The numeric ID of the interaction to edit.
        interaction_type: New type (Meeting, Call, Email, Conference, Virtual) or empty.
        interaction_date: New date YYYY-MM-DD, or empty to keep unchanged.
        products_discussed: New products list, or empty to keep unchanged.
        notes: New/updated notes, or empty to keep unchanged.
        sentiment: New sentiment (Positive, Neutral, Negative), or empty.
        samples_provided: New samples value, or empty to keep unchanged.
        follow_up_required: 'true' or 'false', or empty to keep unchanged.
    """
    db = SessionLocal()
    try:
        try:
            target_id = int(str(interaction_id).strip())
        except ValueError:
            return f"ERROR: '{interaction_id}' is not a valid interaction ID (must be a number)."
        row = db.query(Interaction).filter(Interaction.id == target_id).first()
        if not row:
            return f"ERROR: No interaction with ID {interaction_id} found. Use get_interaction_history to list IDs."

        changed: list[str] = []
        if interaction_type.strip():
            itype = interaction_type.strip().title()
            if itype in VALID_TYPES:
                row.interaction_type = itype
                changed.append(f"type -> {itype}")
        if interaction_date.strip():
            try:
                row.interaction_date = _parse_date(interaction_date)
                changed.append(f"date -> {row.interaction_date}")
            except ValueError:
                pass
        if products_discussed.strip():
            row.products_discussed = products_discussed.strip()
            changed.append(f"products -> {row.products_discussed}")
        if notes.strip():
            row.notes = notes.strip()
            changed.append("notes updated")
        if sentiment.strip():
            senti = sentiment.strip().title()
            if senti in VALID_SENTIMENTS:
                row.sentiment = senti
                changed.append(f"sentiment -> {senti}")
        if samples_provided.strip():
            row.samples_provided = samples_provided.strip()
            changed.append(f"samples -> {row.samples_provided}")
        if follow_up_required.strip().lower() in ("true", "false", "yes", "no"):
            row.follow_up_required = follow_up_required.strip().lower() in ("true", "yes")
            changed.append(f"follow-up -> {row.follow_up_required}")

        if not changed:
            return "Nothing was changed — no valid fields were provided."
        db.commit()
        return f"SUCCESS: Interaction {interaction_id} updated ({'; '.join(changed)})."
    finally:
        db.close()


@tool
def get_interaction_history(hcp_name: str = "", limit: str = "5") -> str:
    """Get the most recent logged interactions. Provide an HCP name to filter by that
    doctor, or leave it empty to see the latest interactions across all HCPs.
    Useful to find an interaction ID before editing.

    Args:
        hcp_name: Optional HCP name to filter by (e.g. 'Dr. Rao'), empty for all.
        limit: Maximum number of interactions to return, as a string (default '5').
    """
    db = SessionLocal()
    try:
        q = db.query(Interaction).order_by(Interaction.id.desc())
        if hcp_name.strip():
            hcp = _find_hcp(db, hcp_name)
            if not hcp:
                return f"ERROR: No HCP named '{hcp_name}' found."
            q = q.filter(Interaction.hcp_id == hcp.id)
        try:
            n = int(str(limit).strip())
        except ValueError:
            n = 5
        rows = q.limit(max(1, min(n, 20))).all()
        if not rows:
            return "No interactions logged yet."
        return "\n".join(_interaction_line(i) for i in rows)
    finally:
        db.close()


@tool
def schedule_follow_up(hcp_name: str, due_date: str = "tomorrow", note: str = "") -> str:
    """Schedule a follow-up reminder with an HCP (e.g. send literature, book next visit,
    share trial data). Use when the rep asks to be reminded or to plan the next touchpoint.

    Args:
        hcp_name: Name of the HCP the follow-up is for.
        due_date: When the follow-up is due: YYYY-MM-DD, 'tomorrow' or 'next week'.
        note: What needs to be done at the follow-up.
    """
    db = SessionLocal()
    try:
        hcp = _find_hcp(db, hcp_name)
        if not hcp:
            return f"ERROR: No HCP named '{hcp_name}' found. Use search_hcps first."
        try:
            due = _parse_date(due_date)
        except ValueError:
            due = date.today() + timedelta(days=1)
        row = FollowUp(hcp_id=hcp.id, due_date=due, note=note.strip())
        db.add(row)
        db.commit()
        db.refresh(row)
        return f"SUCCESS: Follow-up {row.id} scheduled with {hcp.name} on {due}: {note or 'no note'}."
    finally:
        db.close()


@tool
def get_crm_stats(dummy: str = "") -> str:
    """Get quick CRM analytics: total interactions, breakdown by type and sentiment,
    number of pending follow-ups and most-contacted HCPs. Use when the rep asks for
    a summary of their activity or performance.

    Args:
        dummy: Ignored. Pass an empty string.
    """
    db = SessionLocal()
    try:
        total = db.query(func.count(Interaction.id)).scalar() or 0
        if total == 0:
            return "No interactions logged yet — nothing to analyse."
        by_type = db.query(Interaction.interaction_type, func.count()).group_by(
            Interaction.interaction_type
        ).all()
        by_sent = db.query(Interaction.sentiment, func.count()).group_by(
            Interaction.sentiment
        ).all()
        pending = (
            db.query(func.count(FollowUp.id)).filter(FollowUp.status == "pending").scalar() or 0
        )
        top = (
            db.query(HCP.name, func.count(Interaction.id).label("n"))
            .join(Interaction, Interaction.hcp_id == HCP.id)
            .group_by(HCP.name)
            .order_by(func.count(Interaction.id).desc())
            .limit(3)
            .all()
        )
        return (
            f"Total interactions: {total}\n"
            f"By type: {', '.join(f'{t}: {c}' for t, c in by_type)}\n"
            f"By sentiment: {', '.join(f'{s}: {c}' for s, c in by_sent)}\n"
            f"Pending follow-ups: {pending}\n"
            f"Most contacted: {', '.join(f'{n} ({c})' for n, c in top)}"
        )
    finally:
        db.close()


AGENT_TOOLS = [
    search_hcps,
    log_interaction,
    edit_interaction,
    get_interaction_history,
    schedule_follow_up,
    get_crm_stats,
]

# Tools that modify CRM data — used to tell the frontend to refresh its lists
MUTATING_TOOLS = {"log_interaction", "edit_interaction", "schedule_follow_up"}
