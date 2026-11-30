from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.database import get_db

router = APIRouter(tags=["genes"])


def _gene_select() -> str:
    return """
        SELECT g.gene_id,g.gene_name,g.gene_chr AS chr,g.gene_start AS start_pos,g.gene_end AS end_pos,
               CASE WHEN g.gene_strand=-1 THEN '-' ELSE '+' END AS strand,
               COALESCE(g.gene_type,'unclassified') AS gene_type,g.genome_version,
               (SELECT COUNT(*) FROM transcript t WHERE t.gene_id=g.gene_id) AS transcript_count,
               (SELECT COUNT(DISTINCT r.enh_id) FROM transcript t JOIN enhancer_transcript r ON r.transcript_id=t.transcript_id WHERE t.gene_id=g.gene_id) AS enhancer_count
          FROM gene g
    """


@router.get("/genes")
def get_genes(
    keyword: str | None = None,
    tissue: str | None = None,
    chr: str | None = None,
    gene_type: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    where = []
    params: dict = {}
    if keyword:
        where.append("""(g.gene_id LIKE :keyword OR g.gene_name LIKE :keyword OR EXISTS (
            SELECT 1 FROM transcript t WHERE t.gene_id=g.gene_id AND (t.transcript_id LIKE :keyword OR t.transcript_name LIKE :keyword)))""")
        params["keyword"] = f"%{keyword.strip()}%"
    if chr:
        where.append("g.gene_chr=:chr")
        params["chr"] = chr
    if gene_type:
        where.append("g.gene_type=:gene_type")
        params["gene_type"] = gene_type
    if tissue:
        where.append("""EXISTS (SELECT 1 FROM expression ex JOIN sample s ON s.srr_id=ex.srr_id
            WHERE ex.gene_id=g.gene_id AND (s.tissue_id=:tissue_exact OR s.tissue LIKE :tissue))""")
        params.update(tissue=f"%{tissue.strip()}%", tissue_exact=tissue.strip())
    clause = " WHERE " + " AND ".join(where) if where else ""
    total = db.scalar(text("SELECT COUNT(*) FROM gene g" + clause), params) or 0
    params.update(limit=page_size, offset=(page - 1) * page_size)
    items = [dict(row) for row in db.execute(text(_gene_select() + clause + " ORDER BY g.gene_chr,g.gene_start,g.gene_id LIMIT :limit OFFSET :offset"), params).mappings().all()]
    return {"total": total, "page": page, "page_size": page_size, "items": items, "applied_tissue": tissue, "data_status": "mysql-live"}


@router.get("/genes/{gene_id}")
def get_gene(gene_id: str, db: Session = Depends(get_db)):
    row = db.execute(text(_gene_select() + " WHERE g.gene_id=:gene_id"), {"gene_id": gene_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Gene not found")
    item = dict(row)
    transcripts = db.execute(text("SELECT transcript_id,transcript_name FROM transcript WHERE gene_id=:gene_id ORDER BY transcript_id"), {"gene_id": gene_id}).mappings().all()
    return {**item, "transcripts": [dict(x) for x in transcripts], "assembly": item.get("genome_version") or "Sus_scrofa_11.1", "data_status": "mysql-live"}
