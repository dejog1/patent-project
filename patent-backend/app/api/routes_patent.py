from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.deps import get_db
from app.models.patent import Patent, LegalStatusEnum
from app.integrations.uspto_client import search_automotive_connectors_us

router = APIRouter()


@router.get("/patent/{patent_id}")
async def get_patent(patent_id: str, db: Session = Depends(get_db)):
    patent = db.query(Patent).filter(Patent.id == patent_id).first()
    if not patent:
        raise HTTPException(status_code=404, detail="Patent not found")
    return {
        "id": str(patent.id),
        "publication_number": patent.publication_number,
        "title": patent.title,
        "abstract": patent.abstract,
        "assignee": patent.assignee,
        "jurisdiction": patent.jurisdiction,
        "legal_status": patent.legal_status.value if patent.legal_status else "UNKNOWN",
    }


@router.post("/admin/fetch-uspto-demo")
async def fetch_uspto_demo(db: Session = Depends(get_db)):
    """
    Call USPTO PatentsView PatentSearch API for a few automotive connector-related patents,
    map them into our Patent model, and store them in the local DB.
    """
    try:
        raw_results = search_automotive_connectors_us(max_results=10)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"USPTO API error: {e!r}")

    imported = 0
    for item in raw_results:
        pub_no = item.get("publication_number")
        if not pub_no:
            continue

        existing = db.query(Patent).filter_by(publication_number=pub_no).first()
        if existing:
            continue

        p = Patent(
            publication_number=pub_no,
            application_number=None,
            title=item.get("title") or "No title",
            abstract=item.get("abstract") or "",
            assignee=item.get("assignee"),
            jurisdiction=item.get("jurisdiction") or "US",
            ipc_classes=None,
            cpc_classes=None,
            legal_status=LegalStatusEnum.UNKNOWN,
            source="USPTO_PATENTSVIEW",
            raw_source_id=pub_no,
        )
        # simple ISO date string
        if item.get("publication_date"):
            try:
                from datetime import datetime
                p.publication_date = datetime.fromisoformat(item["publication_date"]).date()
            except Exception:
                pass

        db.add(p)
        imported += 1

    db.commit()

    return {
        "message": "USPTO demo fetch completed.",
        "imported": imported,
        "fetched": len(raw_results),
    }
