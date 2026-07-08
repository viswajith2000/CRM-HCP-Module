"""REST endpoints for interactions (structured-form flow) and follow-ups."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Interaction, FollowUp, HCP
from ..schemas import InteractionCreate, InteractionUpdate, InteractionOut, FollowUpOut
from ..agent.summarizer import summarize_interaction

router = APIRouter(prefix="/api", tags=["interactions"])


@router.get("/interactions", response_model=list[InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    return db.query(Interaction).order_by(Interaction.id.desc()).all()


@router.post("/interactions", response_model=InteractionOut, status_code=201)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    hcp = db.query(HCP).filter(HCP.id == payload.hcp_id).first()
    if not hcp:
        raise HTTPException(404, "HCP not found")

    row = Interaction(**payload.model_dump())
    row.summary = summarize_interaction(
        hcp=hcp.name,
        itype=payload.interaction_type,
        idate=payload.interaction_date.isoformat(),
        products=payload.products_discussed or "none",
        samples=payload.samples_provided or "none",
        sentiment=payload.sentiment,
        follow_up="yes" if payload.follow_up_required else "no",
        notes=payload.notes or "none",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.put("/interactions/{interaction_id}", response_model=InteractionOut)
def update_interaction(
    interaction_id: int, payload: InteractionUpdate, db: Session = Depends(get_db)
):
    row = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not row:
        raise HTTPException(404, "Interaction not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/interactions/{interaction_id}", status_code=204)
def delete_interaction(interaction_id: int, db: Session = Depends(get_db)):
    row = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not row:
        raise HTTPException(404, "Interaction not found")
    db.delete(row)
    db.commit()


@router.get("/followups", response_model=list[FollowUpOut])
def list_followups(db: Session = Depends(get_db)):
    return db.query(FollowUp).order_by(FollowUp.due_date).all()
