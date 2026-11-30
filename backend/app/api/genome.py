from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/genome", tags=["genome browser"])

TRACKS = [
    {"key": "genes", "name": "Gene Annotation", "type": "annotation", "enabled": True},
    {"key": "enhancers", "name": "Enhancers", "type": "annotation", "enabled": True},
    {"key": "erna", "name": "eRNA Expression", "type": "annotation", "enabled": True},
    {"key": "atac", "name": "ATAC-seq", "type": "annotation", "enabled": True},
    {"key": "h3k27ac", "name": "H3K27ac", "type": "annotation", "enabled": True},
    {"key": "h3k4me1", "name": "H3K4me1", "type": "annotation", "enabled": True},
    {"key": "tfbs", "name": "TFBS", "type": "annotation", "enabled": True},
    {"key": "snp_eqtl", "name": "SNP/eQTL", "type": "annotation", "enabled": True},
]

LOCUS_INDEX = {
    "GENEA": ("chr1:100000-120000", "gene"),
    "ENHANCERA": ("chr1:100000-120000", "enhancer"),
    "IGF2": ("chr2:1484000-1528000", "gene"),
    "MYOD1": ("chr2:4876000-4895000", "gene"),
    "PPARG": ("chr13:8930000-9040000", "gene"),
    "PERE000001": ("chr1:1274500-1295320", "enhancer"),
    "PERE000002": ("chr2:4866210-4886960", "enhancer"),
    "PERE000003": ("chr4:8931200-8952140", "enhancer"),
}


@router.get("/tracks")
def list_tracks():
    return TRACKS


@router.get("/locus")
def find_locus(keyword: str = Query(min_length=1, max_length=120)):
    cleaned = keyword.strip()
    if cleaned.lower().startswith("chr") and ":" in cleaned and "-" in cleaned:
        return {"keyword": cleaned, "locus": cleaned.replace(",", ""), "type": "coordinate"}
    result = LOCUS_INDEX.get(cleaned.upper())
    if not result:
        raise HTTPException(status_code=404, detail="The keyword was not found in the demonstration index.")
    locus, feature_type = result
    return {"keyword": cleaned, "locus": locus, "type": feature_type}
