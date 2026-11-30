from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.database import get_db

router = APIRouter(tags=["annotations"])


@router.get("/annotations")
def get_annotations(
    tissue: str | None = None,
    enhancer_id: str | None = None,
    chr: str | None = None,
    db: Session = Depends(get_db),
):
    where = []
    params: dict = {}
    if enhancer_id:
        where.append("e.enh_id=:enh_id")
        params["enh_id"] = enhancer_id
    if chr:
        where.append("e.chr=:chr")
        params["chr"] = chr
    if tissue:
        where.append("""EXISTS (SELECT 1 FROM enhancer_erna er WHERE er.enh_id=e.enh_id
            AND (er.tissue_id=:tissue_exact OR er.tissue LIKE :tissue))""")
        params.update(tissue=f"%{tissue.strip()}%", tissue_exact=tissue.strip())
    clause = " WHERE " + " AND ".join(where) if where else ""
    query = """
        SELECT e.enh_id,e.chr,e.start_pos,e.end_pos,
               COALESCE((SELECT MAX(er.tissue) FROM enhancer_erna er WHERE er.enh_id=e.enh_id),'Unspecified') AS tissue,
               (SELECT COUNT(*) FROM enhancer_cpg x WHERE x.enh_id=e.enh_id) AS cpg_count,
               (SELECT COUNT(*) FROM enhancer_snp x WHERE x.enh_id=e.enh_id) AS snp_count,
               COALESCE((SELECT GROUP_CONCAT(DISTINCT te.te_type SEPARATOR ',') FROM enhancer_te x JOIN transposable_element te ON te.te_id=x.te_id WHERE x.enh_id=e.enh_id),'—') AS te_type,
               EXISTS(SELECT 1 FROM enhancer_super x WHERE x.enh_id=e.enh_id) AS is_super_enhancer,
               (SELECT COUNT(*) FROM tfbs x WHERE x.enh_id=e.enh_id) AS tfbs_count,
               COALESCE((SELECT MAX(er.confidence_score) FROM enhancer_erna er WHERE er.enh_id=e.enh_id),e.conservation_score,0) AS confidence
          FROM enhancer e
    """ + clause + " ORDER BY e.chr,e.start_pos LIMIT 5000"
    items = []
    for row in db.execute(text(query), params).mappings().all():
        item = dict(row)
        item["is_super_enhancer"] = bool(item["is_super_enhancer"])
        item["confidence"] = float(item["confidence"] or 0)
        items.append(item)
    return {"total": len(items), "items": items, "data_status": "mysql-live"}
