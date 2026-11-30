from pydantic import BaseModel


class Enhancer(BaseModel):
    enh_id: str
    chr: str
    start_pos: int
    end_pos: int
    length: int
    tissue_count: int
    tsi: float
    confidence: float
    category: str
    target_genes: list[str]


class Gene(BaseModel):
    gene_id: str
    gene_name: str
    chr: str
    start_pos: int
    end_pos: int
    strand: str
    gene_type: str
    transcript_count: int
    enhancer_count: int


class Annotation(BaseModel):
    enh_id: str
    tissue: str
    cpg_count: int
    snp_count: int
    te_type: str
    is_super_enhancer: bool
    tfbs_count: int
    confidence: float


class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[dict]
