"""Seed the database with sample HCPs so the demo works out of the box."""
from .database import SessionLocal
from .models import HCP

SAMPLE_HCPS = [
    dict(name="Dr. Asha Menon", specialty="Cardiology", hospital="Apollo Hospitals",
         city="Chennai", email="asha.menon@apollo.example", phone="+91 98400 11111"),
    dict(name="Dr. Rajesh Kumar", specialty="Oncology", hospital="AIIMS",
         city="New Delhi", email="rajesh.kumar@aiims.example", phone="+91 98100 22222"),
    dict(name="Dr. Priya Sharma", specialty="Endocrinology", hospital="Fortis Healthcare",
         city="Mumbai", email="priya.sharma@fortis.example", phone="+91 98200 33333"),
    dict(name="Dr. Vikram Rao", specialty="Neurology", hospital="Manipal Hospital",
         city="Bengaluru", email="vikram.rao@manipal.example", phone="+91 98450 44444"),
    dict(name="Dr. Sarah Thomas", specialty="General Medicine", hospital="CMC Vellore",
         city="Vellore", email="sarah.thomas@cmc.example", phone="+91 98430 55555"),
]


def seed_if_empty() -> None:
    db = SessionLocal()
    try:
        if db.query(HCP).count() == 0:
            db.add_all(HCP(**h) for h in SAMPLE_HCPS)
            db.commit()
    finally:
        db.close()
