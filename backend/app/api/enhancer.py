from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.database import get_db

router = APIRouter(tags=["enhancers"])


@router.get("/statistics")
def get_statistics(db: Session = Depends(get_db)):
    return {
        "enhancers": db.scalar(text("SELECT COUNT(*) FROM enhancer")) or 0,
        "tissues": db.scalar(text("SELECT COUNT(*) FROM tissue_info")) or 0,
        "network_relations": db.scalar(text("SELECT COUNT(*) FROM network_edges")) or 0,
        "expression_samples": db.scalar(text("SELECT COUNT(DISTINCT srr_id) FROM expression")) or 0,
        "data_status": "mysql-live",
    }


def _enhancer_select() -> str:
    return """
        SELECT e.enh_id,e.chr,e.start_pos,e.end_pos,
               COALESCE(e.length,e.end_pos-e.start_pos) AS length,
               COALESCE(et.num_tissues_present,0) AS tissue_count,
               COALESCE(et.tsi,0) AS tsi,
               COALESCE((SELECT MAX(er.confidence_score) FROM enhancer_erna er WHERE er.enh_id=e.enh_id),e.conservation_score,0) AS confidence,
               COALESCE(et.category,e.genome_region,'unclassified') AS category,
               e.genome_region,e.conservation_score,e.genome_version,
               (SELECT GROUP_CONCAT(DISTINCT COALESCE(g.gene_name,g.gene_id) ORDER BY COALESCE(g.gene_name,g.gene_id) SEPARATOR ',')
                  FROM enhancer_transcript rel
                  JOIN transcript tr ON tr.transcript_id=rel.transcript_id
                  JOIN gene g ON g.gene_id=tr.gene_id
                 WHERE rel.enh_id=e.enh_id) AS target_genes_csv
          FROM enhancer e
          LEFT JOIN enhancer_tissue et ON et.enh_id=e.enh_id
    """


@router.get("/enhancers")
def get_enhancers(
    keyword: str | None = None,
    tissue: str | None = None,
    chr: str | None = None,
    start: int | None = None,
    end: int | None = None,
    confidence: float | None = Query(None, ge=0, le=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    where = []
    params: dict = {}
    if keyword:
        where.append("""(e.enh_id LIKE :keyword OR EXISTS (
            SELECT 1 FROM enhancer_transcript r JOIN transcript t ON t.transcript_id=r.transcript_id
            JOIN gene g ON g.gene_id=t.gene_id
            WHERE r.enh_id=e.enh_id AND (g.gene_id LIKE :keyword OR g.gene_name LIKE :keyword)))""")
        params["keyword"] = f"%{keyword.strip()}%"
    if tissue:
        where.append("""(et.active_tissues LIKE :tissue OR EXISTS (
            SELECT 1 FROM enhancer_erna er WHERE er.enh_id=e.enh_id AND (er.tissue_id=:tissue_exact OR er.tissue LIKE :tissue)))""")
        params.update(tissue=f"%{tissue.strip()}%", tissue_exact=tissue.strip())
    if chr:
        where.append("e.chr=:chr")
        params["chr"] = chr
    if start is not None:
        where.append("e.end_pos>=:start")
        params["start"] = start
    if end is not None:
        where.append("e.start_pos<=:end")
        params["end"] = end
    if confidence is not None:
        where.append("COALESCE((SELECT MAX(er.confidence_score) FROM enhancer_erna er WHERE er.enh_id=e.enh_id),e.conservation_score,0)>=:confidence")
        params["confidence"] = confidence
    clause = " WHERE " + " AND ".join(where) if where else ""
    total = db.scalar(text("SELECT COUNT(*) FROM enhancer e LEFT JOIN enhancer_tissue et ON et.enh_id=e.enh_id" + clause), params) or 0
    params.update(limit=page_size, offset=(page - 1) * page_size)
    rows = db.execute(text(_enhancer_select() + clause + " ORDER BY e.chr,e.start_pos,e.enh_id LIMIT :limit OFFSET :offset"), params).mappings().all()
    items = []
    for row in rows:
        item = dict(row)
        item["target_genes"] = [value for value in (item.pop("target_genes_csv") or "").split(",") if value]
        for name in ("tsi", "confidence", "conservation_score"):
            item[name] = float(item[name] or 0)
        items.append(item)
    return {"total": total, "page": page, "page_size": page_size, "items": items, "applied_tissue": tissue, "data_status": "mysql-live"}


@router.get("/enhancers/{enhancer_id}")
def get_enhancer(enhancer_id: str, db: Session = Depends(get_db)):
    row = db.execute(text(_enhancer_select() + " WHERE e.enh_id=:enh_id"), {"enh_id": enhancer_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Enhancer not found")
    item = dict(row)
    item["target_genes"] = [value for value in (item.pop("target_genes_csv") or "").split(",") if value]
    for name in ("tsi", "confidence", "conservation_score"):
        item[name] = float(item[name] or 0)
    return {**item, "assembly": item.get("genome_version") or "Sus_scrofa_11.1", "data_status": "mysql-live"}
