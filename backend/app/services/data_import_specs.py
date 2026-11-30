"""数据导入白名单。

这里是上传模板、字段映射、校验和正式入库共同使用的唯一字段定义。
所有可写表、可写列和匹配键都必须在本文件显式声明，上传内容不能决定 SQL 表名或列名。
"""
from __future__ import annotations

from typing import Any


DATA_TYPE_ENGLISH: dict[str, tuple[str, str]] = {
    "enhancer_basic": ("Enhancer Core Data", "Genomic coordinates and core enhancer attributes. Headerless BED3/BED4 files are supported."),
    "enhancer_epigenomic": ("Enhancer Epigenomic Signals", "H3K27ac, H3K4me1, H3K4me3, and ATAC-seq intervals linked to existing enhancers."),
    "enhancer_erna": ("Tissue-resolved eRNA Expression", "Enhancer-derived RNA expression measurements across tissues."),
    "enhancer_tissue": ("Enhancer Tissue Specificity", "Active tissues, tissue specificity index (TSI), and enhancer activity classification."),
    "gene_transcript": ("Genes and Transcripts", "Gene records and optional transcript annotations using standardized genomic coordinates."),
    "enhancer_transcript": ("Enhancer–Transcript Associations", "Enhancer links to target transcripts and genes, including distance and supporting evidence."),
    "multiomics_cpg": ("CpG Annotations", "CpG loci and methylation-related annotations linked to enhancers."),
    "multiomics_snp": ("SNP Annotations", "Sequence variants and SNP annotations linked to enhancers."),
    "multiomics_te": ("Transposable Element Annotations", "Transposable element overlaps and classifications associated with enhancers."),
    "multiomics_super": ("Super-enhancer Annotations", "Super-enhancer intervals and their constituent enhancer associations."),
    "tfbs": ("TFBS / TFBM Annotations", "Transcription factor binding sites and motifs within enhancer regions."),
    "eqtl": ("eQTL Annotations", "Tissue-resolved eQTL evidence connecting enhancers, variants, and genes."),
    "tissue_info": ("Tissue Dictionary", "Stable tissue identifiers, English names, optional local names, sample counts, and descriptions."),
    "sample_expression": ("Samples and Gene Expression", "Sample metadata and normalized gene expression measurements."),
    "sample_peak": ("Sample Peak Data", "ATAC-seq, ChIP-seq, and related sample-level genomic peaks."),
    "mirna_target": ("miRNA Target Associations", "miRNA targeting relationships for genes and transcripts."),
    "network_nodes": ("Regulatory Network Nodes", "Typed entities used as nodes in the regulatory network."),
    "network_edges": ("Regulatory Network Edges", "Evidence-backed regulatory relationships between existing network nodes."),
}

FIELD_LABELS: dict[str, str] = {
    "enh_id": "Enhancer ID", "gene_id": "Gene ID", "gene_name": "Gene Symbol",
    "transcript_id": "Transcript ID", "tissue_id": "Tissue ID", "tissue": "Tissue Name",
    "tissue_name_en": "English Tissue Name", "tissue_name_cn": "Local-language Tissue Name",
    "chr": "Chromosome", "gene_chr": "Gene Chromosome", "enh_chr": "Enhancer Chromosome",
    "variant_chr": "Variant Chromosome", "super_chr": "Super-enhancer Chromosome",
    "start_pos": "Start Coordinate", "end_pos": "End Coordinate", "gene_start": "Gene Start",
    "gene_end": "Gene End", "enh_start": "Enhancer Start", "enh_end": "Enhancer End",
    "variant_start": "Variant Start", "variant_end": "Variant End", "super_start": "Super-enhancer Start",
    "super_end": "Super-enhancer End", "peaks_start": "Peak Start", "peaks_end": "Peak End",
    "peaks_chr": "Peak Chromosome", "srr_id": "SRA Run ID", "snp_id": "SNP ID",
    "cpg_id": "CpG ID", "tfbs_id": "TFBS Record ID", "erna_id": "eRNA Record ID",
    "eqtl_id": "eQTL Record ID", "expression_id": "Expression Record ID", "peak_id": "Peak Record ID",
    "node_id": "Node ID", "node_name": "Node Name", "node_type": "Node Type",
    "edge_id": "Edge ID", "edge_type": "Relationship Type", "source_node_id": "Source Node ID",
    "target_node_id": "Target Node ID", "source_type": "Source Node Type", "target_type": "Target Node Type",
    "p_value": "P-value", "q_value": "Q-value", "fdr_p_value": "FDR-adjusted P-value",
    "tsi": "Tissue Specificity Index", "tfbs_count": "TFBS Count", "cpg_count": "CpG Count",
    "snp_count": "SNP Count", "expression_level": "Expression Level", "expression_type": "Expression Unit",
    "genome_version": "Reference Assembly", "genome_region": "Genomic Context", "strand": "Strand",
    "gene_strand": "Gene Strand", "gene_type": "Gene Biotype", "confidence": "Confidence",
    "confidence_score": "Confidence Score", "conservation_score": "Conservation Score",
    "sample_count": "Sample Count", "description": "Description", "score": "Score",
}


def english_field_label(name: str) -> str:
    """Return a publication-ready English label for an import field."""
    if name in FIELD_LABELS:
        return FIELD_LABELS[name]
    acronyms = {"id": "ID", "tss": "TSS", "tf": "TF", "te": "TE", "rna": "RNA", "mirna": "miRNA", "fdr": "FDR"}
    return " ".join(acronyms.get(part.lower(), part.capitalize()) for part in name.split("_"))


def english_field_description(field: dict[str, Any]) -> str:
    label = english_field_label(field["field_name"])
    qualifiers = []
    if field.get("is_required"):
        qualifiers.append("required")
    if field.get("is_primary_key"):
        qualifiers.append("primary key")
    if field.get("is_foreign_key"):
        qualifiers.append("foreign-key reference")
    suffix = f" ({', '.join(qualifiers)})" if qualifiers else ""
    return f"Imported value for {label}{suffix}."


PUBLIC_EXAMPLE_OVERRIDES: dict[tuple[str, str], str] = {
    ("network_nodes", "description"): "Candidate regulatory node",
    ("tissue_info", "tissue_name_cn"): "Optional local-language name",
}


def english_example_value(table_name: str, field_name: str, stored_value: Any) -> Any:
    """Return an English-safe example even when a legacy dictionary row contains local text."""
    value = PUBLIC_EXAMPLE_OVERRIDES.get((table_name, field_name), stored_value)
    if isinstance(value, str) and any("\u3400" <= character <= "\u9fff" for character in value):
        return ""
    return value


def f(
    name: str,
    cn: str,
    sql_type: str,
    *targets: tuple[str, str],
    required: bool = False,
    primary: bool = False,
    foreign: bool = False,
    example: str = "",
    aliases: tuple[str, ...] = (),
    description: str = "",
) -> dict[str, Any]:
    return {
        "field_name": name,
        "field_name_cn": cn,
        "data_type_sql": sql_type,
        "targets": list(targets),
        "is_required": required,
        "is_primary_key": primary,
        "is_foreign_key": foreign,
        "example_value": example,
        "aliases": list(aliases),
        "description": description,
    }


def table(
    name: str,
    required: tuple[str, ...],
    match: tuple[str, ...],
    *,
    id_column: str | None = None,
    shared_parent: bool = False,
) -> dict[str, Any]:
    return {
        "name": name,
        "required": list(required),
        "match": list(match),
        "id_column": id_column,
        "shared_parent": shared_parent,
    }


# 表达网络的枚举值必须与 MySQL ENUM 完全一致。
NETWORK_NODE_TYPES = {"TF", "eRNA", "Gene", "Enhancer", "Transcript", "SNP"}
NETWORK_EDGE_TYPES = {
    "TF-eRNA", "eRNA-Gene", "TF-Gene", "Enhancer-Transcript",
    "Enhancer-SNP", "Enhancer-CpG", "Enhancer-TE", "Enhancer-Super",
}


IMPORT_SPECS: dict[str, dict[str, Any]] = {
    "enhancer_basic": {
        "name": "增强子基础数据",
        "description": "增强子坐标与基础属性；无表头 BED3/BED4 会自动生成或读取增强子 ID。",
        "tables": [table("enhancer", ("enh_id", "chr", "start_pos", "end_pos"), ("enh_id",))],
        "scope_options": ["all", "chr", "enh_id", "genome_version"],
        "bed_fields": ["chr", "start_pos", "end_pos", "enh_id", "conservation_score", "genome_region", "genome_version"],
        "coordinates": [("start_pos", "end_pos")],
        "fields": [
            f("enh_id", "增强子ID", "VARCHAR(64)", ("enhancer", "enh_id"), primary=True, example="PERE000001", aliases=("name", "enhancer_id", "id"), description="可留空；BED3 会按坐标生成 ENH_chr_start_end"),
            f("chr", "染色体", "VARCHAR(16)", ("enhancer", "chr"), required=True, example="chr1", aliases=("chrom", "chromosome")),
            f("start_pos", "起始位置", "INT", ("enhancer", "start_pos"), required=True, example="100000", aliases=("start", "chromstart")),
            f("end_pos", "终止位置", "INT", ("enhancer", "end_pos"), required=True, example="101000", aliases=("end", "chromend", "stop")),
            f("length", "长度", "INT", ("enhancer", "length"), example="1000", description="留空时自动按 end-start 计算"),
            f("genome_region", "基因组区域", "VARCHAR(128)", ("enhancer", "genome_region"), example="intergenic", aliases=("region", "category")),
            f("conservation_score", "保守性评分", "DECIMAL(18,10)", ("enhancer", "conservation_score"), example="0.82", aliases=("score", "conservation")),
            f("genome_version", "基因组版本", "VARCHAR(64)", ("enhancer", "genome_version"), example="Sus_scrofa_11.1", aliases=("assembly", "version")),
        ],
    },
    "enhancer_epigenomic": {
        "name": "增强子表观组学数据",
        "description": "H3K27ac、H3K4me1、H3K4me3 与 ATAC 区间；增强子必须已存在。",
        "tables": [table("enhancer_epigenomic", ("enh_id",), ("enh_id",))],
        "scope_options": ["all", "enh_id"],
        "bed_fields": ["chr", "start_pos", "end_pos", "enh_id", "signal_type", "signal_value"],
        "coordinates": [("start_pos", "end_pos"), ("h3k27ac_start", "h3k27ac_end"), ("h3k4me1_start", "h3k4me1_end"), ("h3k4me3_start", "h3k4me3_end"), ("atac_start", "atac_end")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", True)],
        "fields": [
            f("enh_id", "增强子ID", "VARCHAR(64)", ("enhancer_epigenomic", "enh_id"), required=True, primary=True, foreign=True, example="PERE000001", aliases=("name", "enhancer_id")),
            f("chr", "BED染色体（辅助）", "VARCHAR(16)", example="chr1", aliases=("chrom", "chromosome")),
            f("start_pos", "BED起始（辅助）", "INT", example="100000", aliases=("start", "chromstart")),
            f("end_pos", "BED终止（辅助）", "INT", example="101000", aliases=("end", "chromend")),
            f("signal_type", "信号类型（辅助）", "VARCHAR(32)", example="H3K27ac", aliases=("mark", "assay"), description="BED 坐标按此值写入对应 mark，默认 H3K27ac"),
            f("signal_value", "信号值（辅助）", "DOUBLE", example="8.6", aliases=("score", "signal")),
            f("h3k27ac_start", "H3K27ac起始", "INT", ("enhancer_epigenomic", "h3k27ac_start"), example="100000"),
            f("h3k27ac_end", "H3K27ac终止", "INT", ("enhancer_epigenomic", "h3k27ac_end"), example="101000"),
            f("h3k4me1_start", "H3K4me1起始", "INT", ("enhancer_epigenomic", "h3k4me1_start"), example="100020"),
            f("h3k4me1_end", "H3K4me1终止", "INT", ("enhancer_epigenomic", "h3k4me1_end"), example="100980"),
            f("h3k4me3_start", "H3K4me3起始", "INT", ("enhancer_epigenomic", "h3k4me3_start"), example=""),
            f("h3k4me3_end", "H3K4me3终止", "INT", ("enhancer_epigenomic", "h3k4me3_end"), example=""),
            f("atac_start", "ATAC起始", "INT", ("enhancer_epigenomic", "atac_start"), example="100050"),
            f("atac_end", "ATAC终止", "INT", ("enhancer_epigenomic", "atac_end"), example="100900"),
        ],
    },
    "enhancer_erna": {
        "name": "eRNA组织表达数据",
        "description": "增强子 eRNA 在组织中的表达量。",
        "tables": [table("enhancer_erna", ("enh_id",), ("enh_id", "tissue_id", "expression_type"), id_column="erna_id")],
        "scope_options": ["all", "tissue_id", "enh_id"],
        "bed_fields": ["chr", "start_pos", "end_pos", "enh_id", "expression_level", "tissue_id", "expression_type"],
        "coordinates": [("start_pos", "end_pos")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", True), ("tissue_id", "tissue_info", "tissue_id", False)],
        "fields": [
            f("erna_id", "eRNA记录ID", "BIGINT", ("enhancer_erna", "erna_id"), primary=True, example="", description="自增字段，通常留空"),
            f("enh_id", "增强子ID", "VARCHAR(64)", ("enhancer_erna", "enh_id"), required=True, foreign=True, example="PERE000001", aliases=("name", "enhancer_id")),
            f("tissue_id", "组织ID", "VARCHAR(32)", ("enhancer_erna", "tissue_id"), foreign=True, example="TIS001"),
            f("tissue", "组织名称", "VARCHAR(128)", ("enhancer_erna", "tissue"), example="Skeletal muscle"),
            f("expression_level", "表达量", "DECIMAL(18,6)", ("enhancer_erna", "expression_level"), example="12.5", aliases=("value", "tpm", "score")),
            f("expression_type", "表达类型", "VARCHAR(32)", ("enhancer_erna", "expression_type"), example="TPM", aliases=("unit",)),
            f("confidence_score", "置信度", "DECIMAL(12,6)", ("enhancer_erna", "confidence_score"), example="0.95", aliases=("confidence",)),
            f("chr", "BED染色体（辅助）", "VARCHAR(16)", example="chr1", aliases=("chrom",)),
            f("start_pos", "BED起始（辅助）", "INT", example="100000", aliases=("start",)),
            f("end_pos", "BED终止（辅助）", "INT", example="101000", aliases=("end",)),
        ],
    },
    "enhancer_tissue": {
        "name": "增强子组织特异性数据",
        "description": "增强子活跃组织列表、TSI 与组织分类。",
        "tables": [table("enhancer_tissue", ("enh_id",), ("enh_id",))],
        "scope_options": ["all", "enh_id"],
        "bed_fields": ["chr", "start_pos", "end_pos", "enh_id", "tsi", "active_tissues", "category"],
        "coordinates": [("start_pos", "end_pos")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", True)],
        "fields": [
            f("enh_id", "增强子ID", "VARCHAR(64)", ("enhancer_tissue", "enh_id"), required=True, primary=True, foreign=True, example="PERE000001", aliases=("name", "enhancer_id")),
            f("active_tissues", "活跃组织", "TEXT", ("enhancer_tissue", "active_tissues"), example="Skeletal muscle,Liver", aliases=("tissues", "tissue")),
            f("tsi", "组织特异性指数", "DECIMAL(12,6)", ("enhancer_tissue", "tsi"), example="0.81"),
            f("num_tissues_present", "活跃组织数", "INT", ("enhancer_tissue", "num_tissues_present"), example="2", aliases=("tissue_count",)),
            f("category", "特异性分类", "VARCHAR(64)", ("enhancer_tissue", "category"), example="tissue-specific"),
            f("chr", "BED染色体（辅助）", "VARCHAR(16)", example="chr1", aliases=("chrom",)),
            f("start_pos", "BED起始（辅助）", "INT", example="100000", aliases=("start",)),
            f("end_pos", "BED终止（辅助）", "INT", example="101000", aliases=("end",)),
        ],
    },
    "gene_transcript": {
        "name": "基因与转录本数据",
        "description": "基因及可选转录本；BED6 的 name/strand 会映射为 gene_id/gene_strand。",
        "tables": [
            table("gene", ("gene_id", "gene_chr", "gene_start", "gene_end", "gene_strand"), ("gene_id",)),
            table("transcript", ("transcript_id", "gene_id"), ("transcript_id",)),
        ],
        "scope_options": ["all", "chr", "gene_id", "genome_version"],
        "bed_fields": ["gene_chr", "gene_start", "gene_end", "gene_id", "score", "gene_strand", "gene_name", "gene_type", "transcript_id", "transcript_name"],
        "coordinates": [("gene_start", "gene_end")],
        "fields": [
            f("gene_id", "基因ID", "VARCHAR(64)", ("gene", "gene_id"), ("transcript", "gene_id"), primary=True, example="ENSSSCG000000001", aliases=("name", "id"), description="可留空；BED3 会按坐标生成 GENE_chr_start_end"),
            f("gene_name", "基因名称", "VARCHAR(128)", ("gene", "gene_name"), example="IGF2", aliases=("symbol",)),
            f("gene_chr", "染色体", "VARCHAR(16)", ("gene", "gene_chr"), required=True, example="chr2", aliases=("chr", "chrom", "chromosome")),
            f("gene_start", "起始位置", "INT", ("gene", "gene_start"), required=True, example="1486200", aliases=("start", "start_pos", "chromstart")),
            f("gene_end", "终止位置", "INT", ("gene", "gene_end"), required=True, example="1519800", aliases=("end", "end_pos", "chromend")),
            f("gene_length", "基因长度", "INT", ("gene", "gene_length"), example="33600", description="留空时自动计算"),
            f("gene_strand", "链方向", "TINYINT", ("gene", "gene_strand"), example="1", aliases=("strand",), description="接受 1/-1 或 +/-；留空默认为 1"),
            f("gene_type", "基因类型", "VARCHAR(64)", ("gene", "gene_type"), example="protein_coding"),
            f("genome_version", "基因组版本", "VARCHAR(64)", ("gene", "genome_version"), example="Sus_scrofa_11.1", aliases=("assembly", "version")),
            f("transcript_id", "转录本ID", "VARCHAR(64)", ("transcript", "transcript_id"), primary=True, foreign=True, example="ENSSSCT000000001"),
            f("transcript_name", "转录本名称", "VARCHAR(128)", ("transcript", "transcript_name"), example="IGF2-201"),
            f("score", "BED评分（辅助）", "DOUBLE", example="0"),
        ],
    },
    "enhancer_transcript": {
        "name": "增强子-转录本关联数据",
        "description": "增强子与转录本的调控关联。",
        "tables": [table("enhancer_transcript", ("enh_id", "transcript_id"), ("enh_id", "transcript_id"))],
        "scope_options": ["all", "enh_id", "transcript_id"],
        "bed_fields": ["chr", "start_pos", "end_pos", "enh_id", "transcript_id", "relation_score", "distance_to_tss", "evidence_type"],
        "coordinates": [("start_pos", "end_pos")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", True), ("transcript_id", "transcript", "transcript_id", True)],
        "fields": [
            f("enh_id", "增强子ID", "VARCHAR(64)", ("enhancer_transcript", "enh_id"), required=True, primary=True, foreign=True, example="PERE000001", aliases=("name", "enhancer_id")),
            f("transcript_id", "转录本ID", "VARCHAR(64)", ("enhancer_transcript", "transcript_id"), required=True, primary=True, foreign=True, example="ENSSSCT000000001"),
            f("distance_to_tss", "距TSS距离", "INT", ("enhancer_transcript", "distance_to_tss"), example="12000", aliases=("distance",)),
            f("relation_score", "关联评分", "DECIMAL(12,6)", ("enhancer_transcript", "relation_score"), example="0.88", aliases=("score",)),
            f("evidence_type", "证据类型", "VARCHAR(128)", ("enhancer_transcript", "evidence_type"), example="proximity"),
            f("chr", "BED染色体（辅助）", "VARCHAR(16)", example="chr1", aliases=("chrom",)),
            f("start_pos", "BED起始（辅助）", "INT", example="100000", aliases=("start",)),
            f("end_pos", "BED终止（辅助）", "INT", example="101000", aliases=("end",)),
        ],
    },
    "multiomics_cpg": {
        "name": "CpG岛注释数据",
        "description": "CpG 岛及其与增强子的关联。cpg_id 留空时按坐标复用或新建。",
        "tables": [
            table("cpg_island", ("chr", "start_pos", "end_pos"), ("chr", "start_pos", "end_pos"), id_column="cpg_id", shared_parent=True),
            table("enhancer_cpg", ("enh_id", "cpg_id"), ("enh_id", "cpg_id")),
        ],
        "scope_options": ["all", "chr", "enh_id"],
        "bed_fields": ["chr", "start_pos", "end_pos", "enh_id", "quality_score", "methylation_score", "cg_number"],
        "coordinates": [("start_pos", "end_pos")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", False)],
        "fields": [
            f("cpg_id", "CpG岛ID", "BIGINT", ("cpg_island", "cpg_id"), ("enhancer_cpg", "cpg_id"), primary=True, example="", description="自增字段，通常留空"),
            f("chr", "染色体", "VARCHAR(16)", ("cpg_island", "chr"), required=True, example="chr1", aliases=("chrom", "chromosome")),
            f("start_pos", "起始位置", "INT", ("cpg_island", "start_pos"), required=True, example="100000", aliases=("start", "chromstart")),
            f("end_pos", "终止位置", "INT", ("cpg_island", "end_pos"), required=True, example="100800", aliases=("end", "chromend")),
            f("cg_number", "CG数量", "INT", ("cpg_island", "cg_number"), example="42"),
            f("length_bp", "长度", "INT", ("cpg_island", "length_bp"), example="800", description="留空时自动计算"),
            f("cpg_density", "CpG密度", "DECIMAL(12,4)", ("cpg_island", "cpg_density"), example="0.18"),
            f("gc_content", "GC含量", "DECIMAL(12,4)", ("cpg_island", "gc_content"), example="0.62"),
            f("cpg_oe_ratio", "CpG观察/期望比", "DECIMAL(12,4)", ("cpg_island", "cpg_oe_ratio"), example="0.75"),
            f("methylation_score", "甲基化评分", "DECIMAL(12,4)", ("cpg_island", "methylation_score"), example="0.34"),
            f("quality_score", "质量评分", "DECIMAL(12,4)", ("cpg_island", "quality_score"), example="0.95", aliases=("score",)),
            f("enh_id", "关联增强子ID", "VARCHAR(64)", ("enhancer_cpg", "enh_id"), foreign=True, example="PERE000001", aliases=("name", "enhancer_id")),
            f("distance", "与增强子距离", "INT", ("enhancer_cpg", "distance"), example="0"),
            f("overlap_bp", "重叠碱基数", "INT", ("enhancer_cpg", "overlap_bp"), example="400"),
        ],
    },
    "multiomics_snp": {
        "name": "SNP注释数据",
        "description": "SNP 基础信息及其与增强子的关联。",
        "tables": [
            table("snp", ("snp_id", "chr", "pos"), ("snp_id",), shared_parent=True),
            table("enhancer_snp", ("enh_id", "snp_id"), ("enh_id", "snp_id")),
        ],
        "scope_options": ["all", "chr", "enh_id"],
        "bed_fields": ["chr", "pos", "end_pos", "snp_id", "trait", "enh_id", "distance", "overlap_flag"],
        "coordinates": [("pos", "end_pos")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", False)],
        "fields": [
            f("snp_id", "SNP ID", "VARCHAR(64)", ("snp", "snp_id"), ("enhancer_snp", "snp_id"), required=True, primary=True, example="rs123456", aliases=("name", "id")),
            f("chr", "染色体", "VARCHAR(16)", ("snp", "chr"), required=True, example="chr2", aliases=("chrom", "chromosome")),
            f("pos", "位点", "INT", ("snp", "pos"), required=True, example="1486200", aliases=("position", "start", "start_pos", "chromstart")),
            f("end_pos", "BED终止（辅助）", "INT", example="1486201", aliases=("end", "chromend")),
            f("trait", "性状", "VARCHAR(255)", ("snp", "trait"), example="growth"),
            f("primary_category", "一级分类", "VARCHAR(128)", ("snp", "primary_category"), example="production"),
            f("secondary_category", "二级分类", "VARCHAR(128)", ("snp", "secondary_category"), example="body weight"),
            f("enh_id", "关联增强子ID", "VARCHAR(64)", ("enhancer_snp", "enh_id"), foreign=True, example="PERE000001", aliases=("enhancer_id",)),
            f("distance", "与增强子距离", "INT", ("enhancer_snp", "distance"), example="0"),
            f("overlap_flag", "是否重叠", "TINYINT", ("enhancer_snp", "overlap_flag"), example="1", aliases=("overlap",)),
        ],
    },
    "multiomics_te": {
        "name": "转座元件注释数据",
        "description": "转座元件及其与增强子的重叠关系。",
        "tables": [
            table("transposable_element", ("chr", "start_pos", "end_pos"), ("chr", "start_pos", "end_pos", "name"), id_column="te_id", shared_parent=True),
            table("enhancer_te", ("enh_id", "te_id"), ("enh_id", "te_id")),
        ],
        "scope_options": ["all", "chr", "enh_id"],
        "bed_fields": ["chr", "start_pos", "end_pos", "name", "te_type", "enh_id", "overlap_bp"],
        "coordinates": [("start_pos", "end_pos")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", False)],
        "fields": [
            f("te_id", "转座元件ID", "BIGINT", ("transposable_element", "te_id"), ("enhancer_te", "te_id"), primary=True, example="", description="自增字段，通常留空"),
            f("chr", "染色体", "VARCHAR(16)", ("transposable_element", "chr"), required=True, example="chr3", aliases=("chrom", "chromosome")),
            f("start_pos", "起始位置", "INT", ("transposable_element", "start_pos"), required=True, example="300000", aliases=("start", "chromstart")),
            f("end_pos", "终止位置", "INT", ("transposable_element", "end_pos"), required=True, example="300500", aliases=("end", "chromend")),
            f("name", "元件名称", "VARCHAR(128)", ("transposable_element", "name"), example="PRE1", aliases=("element_name",)),
            f("te_type", "元件类型", "VARCHAR(128)", ("transposable_element", "te_type"), example="SINE"),
            f("enh_id", "关联增强子ID", "VARCHAR(64)", ("enhancer_te", "enh_id"), foreign=True, example="PERE000001", aliases=("enhancer_id",)),
            f("overlap_bp", "重叠碱基数", "INT", ("enhancer_te", "overlap_bp"), example="120"),
        ],
    },
    "multiomics_super": {
        "name": "超级增强子注释数据",
        "description": "超级增强子区间及其包含的普通增强子。",
        "tables": [
            table("super_enhancer", ("super_chr", "super_start", "super_end"), ("super_chr", "super_start", "super_end", "tissue_id"), id_column="super_id", shared_parent=True),
            table("enhancer_super", ("enh_id", "super_id"), ("enh_id", "super_id")),
        ],
        "scope_options": ["all", "tissue_id", "chr", "enh_id"],
        "bed_fields": ["super_chr", "super_start", "super_end", "enh_id", "score", "tissue_id"],
        "coordinates": [("super_start", "super_end")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", False), ("tissue_id", "tissue_info", "tissue_id", False)],
        "fields": [
            f("super_id", "超级增强子ID", "BIGINT", ("super_enhancer", "super_id"), ("enhancer_super", "super_id"), primary=True, example="", description="自增字段，通常留空"),
            f("super_chr", "染色体", "VARCHAR(16)", ("super_enhancer", "super_chr"), required=True, example="chr4", aliases=("chr", "chrom", "chromosome")),
            f("super_start", "起始位置", "INT", ("super_enhancer", "super_start"), required=True, example="400000", aliases=("start", "start_pos", "chromstart")),
            f("super_end", "终止位置", "INT", ("super_enhancer", "super_end"), required=True, example="410000", aliases=("end", "end_pos", "chromend")),
            f("tissue_id", "组织ID", "VARCHAR(32)", ("super_enhancer", "tissue_id"), foreign=True, example="TIS001"),
            f("score", "评分", "DECIMAL(12,6)", ("super_enhancer", "score"), example="8.9"),
            f("enh_id", "包含的增强子ID", "VARCHAR(64)", ("enhancer_super", "enh_id"), foreign=True, example="PERE000001", aliases=("name", "enhancer_id")),
        ],
    },
    "tfbs": {
        "name": "TFBS/TFBM结合位点数据",
        "description": "增强子内的转录因子结合位点；支持标准 BED 坐标。",
        "tables": [table("tfbs", ("enh_id", "motif_id"), ("enh_id", "motif_id", "chr", "start_pos", "end_pos", "strand"), id_column="tfbs_id")],
        "scope_options": ["all", "enh_id", "chr"],
        "bed_fields": ["chr", "start_pos", "end_pos", "motif_id", "score", "strand", "enh_id", "motif_name", "p_value", "matched_sequence"],
        "coordinates": [("start_pos", "end_pos")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", True)],
        "fields": [
            f("tfbs_id", "TFBS记录ID", "BIGINT", ("tfbs", "tfbs_id"), primary=True, example="", description="自增字段，通常留空"),
            f("enh_id", "增强子ID", "VARCHAR(64)", ("tfbs", "enh_id"), required=True, foreign=True, example="PERE000001", aliases=("enhancer_id",)),
            f("chr", "染色体", "VARCHAR(16)", ("tfbs", "chr"), example="chr1", aliases=("chrom", "chromosome")),
            f("start_pos", "起始位置", "INT", ("tfbs", "start_pos"), example="100100", aliases=("start", "chromstart")),
            f("end_pos", "终止位置", "INT", ("tfbs", "end_pos"), example="100115", aliases=("end", "chromend")),
            f("motif_id", "Motif ID", "VARCHAR(64)", ("tfbs", "motif_id"), required=True, example="MA0065.2", aliases=("name",)),
            f("motif_name", "Motif名称", "VARCHAR(128)", ("tfbs", "motif_name"), example="PPARG"),
            f("strand", "链方向", "CHAR(1)", ("tfbs", "strand"), example="+"),
            f("score", "评分", "DECIMAL(18,6)", ("tfbs", "score"), example="12.6"),
            f("p_value", "P值", "DOUBLE", ("tfbs", "p_value"), example="0.0001"),
            f("matched_sequence", "匹配序列", "VARCHAR(512)", ("tfbs", "matched_sequence"), example="AGGTCAAAGGTCA"),
        ],
    },
    "eqtl": {
        "name": "eQTL注释数据",
        "description": "增强子、变异、基因与组织之间的 eQTL 证据。",
        "tables": [table("eqtl", ("enh_chr", "enh_start", "enh_end", "variant_chr", "variant_start", "variant_end", "gene_id", "snp_id"), ("snp_id", "gene_id", "tissue_id", "enh_chr", "enh_start", "enh_end"), id_column="eqtl_id")],
        "scope_options": ["all", "tissue_id", "chr", "gene_id", "enh_id"],
        "bed_fields": ["enh_chr", "enh_start", "enh_end", "enh_id", "snp_id", "gene_id", "tissue_id", "p_value", "beta"],
        "coordinates": [("enh_start", "enh_end"), ("variant_start", "variant_end")],
        "foreign_keys": [("enh_id", "enhancer", "enh_id", False), ("gene_id", "gene", "gene_id", True), ("tissue_id", "tissue_info", "tissue_id", False)],
        "fields": [
            f("eqtl_id", "eQTL记录ID", "BIGINT", ("eqtl", "eqtl_id"), primary=True, example=""),
            f("enh_id", "增强子ID", "VARCHAR(64)", ("eqtl", "enh_id"), foreign=True, example="PERE000001", aliases=("enhancer_id", "name")),
            f("enh_chr", "增强子染色体", "VARCHAR(16)", ("eqtl", "enh_chr"), required=True, example="chr2", aliases=("chr", "chrom")),
            f("enh_start", "增强子起始", "INT", ("eqtl", "enh_start"), required=True, example="1484000", aliases=("start", "start_pos")),
            f("enh_end", "增强子终止", "INT", ("eqtl", "enh_end"), required=True, example="1485000", aliases=("end", "end_pos")),
            f("tissue_id", "组织ID", "VARCHAR(32)", ("eqtl", "tissue_id"), foreign=True, example="TIS001"),
            f("tissue", "组织名称", "VARCHAR(128)", ("eqtl", "tissue"), example="Skeletal muscle"),
            f("eqtl_type", "eQTL类型", "VARCHAR(64)", ("eqtl", "eqtl_type"), example="cis"),
            f("variant_chr", "变异染色体", "VARCHAR(16)", ("eqtl", "variant_chr"), required=True, example="chr2"),
            f("variant_start", "变异起始", "INT", ("eqtl", "variant_start"), required=True, example="1484500"),
            f("variant_end", "变异终止", "INT", ("eqtl", "variant_end"), required=True, example="1484501"),
            f("gene_id", "基因ID", "VARCHAR(64)", ("eqtl", "gene_id"), required=True, foreign=True, example="ENSSSCG000000001"),
            f("snp_id", "SNP ID", "VARCHAR(128)", ("eqtl", "snp_id"), required=True, example="rs123456"),
            f("distance_to_tss", "距TSS距离", "INT", ("eqtl", "distance_to_tss"), example="12000"),
            f("beta", "效应值", "DECIMAL(18,10)", ("eqtl", "beta"), example="0.42"),
            f("sample_count", "样本数", "INT", ("eqtl", "sample_count"), example="120"),
            f("genotype_count", "基因型数", "INT", ("eqtl", "genotype_count"), example="3"),
            f("p_value", "P值", "DOUBLE", ("eqtl", "p_value"), example="1e-6"),
            f("fdr_p_value", "FDR P值", "DOUBLE", ("eqtl", "fdr_p_value"), example="0.001"),
            f("standard_error", "标准误", "DECIMAL(18,10)", ("eqtl", "standard_error"), example="0.08"),
        ],
    },
    "tissue_info": {
        "name": "组织字典数据",
        "description": "组织 ID、中英文名称与说明；应优先于带 tissue_id 的数据导入。",
        "tables": [table("tissue_info", ("tissue_id", "tissue_name_en"), ("tissue_id",))],
        "scope_options": ["all", "tissue_id"],
        "bed_fields": [],
        "fields": [
            f("tissue_id", "组织ID", "VARCHAR(32)", ("tissue_info", "tissue_id"), required=True, primary=True, example="TIS001"),
            f("tissue_name_en", "英文名称", "VARCHAR(128)", ("tissue_info", "tissue_name_en"), required=True, example="Skeletal muscle", aliases=("tissue", "name")),
            f("tissue_name_cn", "中文名称", "VARCHAR(128)", ("tissue_info", "tissue_name_cn"), example="Optional local-language name"),
            f("sample_count", "样本数", "INT", ("tissue_info", "sample_count"), example="12"),
            f("description", "说明", "TEXT", ("tissue_info", "description"), example="Longissimus dorsi and related muscle samples"),
        ],
    },
    "sample_expression": {
        "name": "样本与表达数据",
        "description": "样本元数据与基因表达矩阵，一行可同时维护样本和表达量。",
        "tables": [
            table("sample", ("srr_id",), ("srr_id",), shared_parent=True),
            table("expression", ("srr_id", "gene_id"), ("srr_id", "gene_id", "expression_type"), id_column="expression_id"),
        ],
        "scope_options": ["all", "tissue_id", "srr_id", "gene_id"],
        "bed_fields": [],
        "foreign_keys": [("tissue_id", "tissue_info", "tissue_id", False), ("gene_id", "gene", "gene_id", True)],
        "fields": [
            f("srr_id", "样本SRR ID", "VARCHAR(64)", ("sample", "srr_id"), ("expression", "srr_id"), required=True, primary=True, example="SRR123456", aliases=("sample_id", "run_id")),
            f("tissue_id", "组织ID", "VARCHAR(32)", ("sample", "tissue_id"), foreign=True, example="TIS001"),
            f("tissue", "组织名称", "VARCHAR(128)", ("sample", "tissue"), example="Skeletal muscle"),
            f("bioproject", "BioProject", "VARCHAR(128)", ("sample", "bioproject"), example="PRJNA000001"),
            f("biosample", "BioSample", "VARCHAR(128)", ("sample", "biosample"), example="SAMN000001"),
            f("expression_id", "表达记录ID", "BIGINT", ("expression", "expression_id"), example=""),
            f("gene_id", "基因ID", "VARCHAR(64)", ("expression", "gene_id"), foreign=True, example="ENSSSCG000000001"),
            f("expression_level", "表达量", "DECIMAL(18,6)", ("expression", "expression_level"), example="26.4", aliases=("value", "tpm")),
            f("expression_type", "表达类型", "VARCHAR(32)", ("expression", "expression_type"), example="TPM", aliases=("unit",)),
        ],
    },
    "sample_peak": {
        "name": "样本峰数据",
        "description": "ATAC/ChIP 等样本峰；支持无表头 BED，BED 第4列为 srr_id。",
        "tables": [table("sample_peak", ("srr_id", "peaks_chr", "peaks_start", "peaks_end"), ("srr_id", "peaks_chr", "peaks_start", "peaks_end"), id_column="peak_id")],
        "scope_options": ["all", "srr_id", "chr"],
        "bed_fields": ["peaks_chr", "peaks_start", "peaks_end", "srr_id", "q_value", "strand", "bioproject", "biosample"],
        "coordinates": [("peaks_start", "peaks_end")],
        "foreign_keys": [("srr_id", "sample", "srr_id", True)],
        "fields": [
            f("peak_id", "峰记录ID", "BIGINT", ("sample_peak", "peak_id"), primary=True, example=""),
            f("srr_id", "样本SRR ID", "VARCHAR(64)", ("sample_peak", "srr_id"), required=True, foreign=True, example="SRR123456", aliases=("name", "sample_id")),
            f("peaks_chr", "染色体", "VARCHAR(16)", ("sample_peak", "peaks_chr"), required=True, example="chr1", aliases=("chr", "chrom")),
            f("peaks_start", "起始位置", "INT", ("sample_peak", "peaks_start"), required=True, example="100000", aliases=("start", "start_pos")),
            f("peaks_end", "终止位置", "INT", ("sample_peak", "peaks_end"), required=True, example="100500", aliases=("end", "end_pos")),
            f("q_value", "Q值", "DOUBLE", ("sample_peak", "q_value"), example="0.001", aliases=("score",)),
            f("bioproject", "BioProject", "VARCHAR(128)", ("sample_peak", "bioproject"), example="PRJNA000001"),
            f("biosample", "BioSample", "VARCHAR(128)", ("sample_peak", "biosample"), example="SAMN000001"),
            f("strand", "BED链方向（辅助）", "CHAR(1)", example="."),
        ],
    },
    "mirna_target": {
        "name": "miRNA靶标数据",
        "description": "miRNA 与基因/转录本靶向关系。",
        "tables": [table("mirna_target", ("mirna",), ("mirna", "target_transcript", "target_gene_id"), id_column="mirna_target_id")],
        "scope_options": ["all", "mirna", "gene_id", "transcript_id"],
        "bed_fields": [],
        "foreign_keys": [("target_gene_id", "gene", "gene_id", False), ("target_transcript", "transcript", "transcript_id", False)],
        "fields": [
            f("mirna_target_id", "记录ID", "BIGINT", ("mirna_target", "mirna_target_id"), primary=True, example=""),
            f("mirna", "miRNA", "VARCHAR(128)", ("mirna_target", "mirna"), required=True, example="ssc-miR-1"),
            f("target_transcript", "靶转录本", "VARCHAR(64)", ("mirna_target", "target_transcript"), foreign=True, example="ENSSSCT000000001", aliases=("transcript_id",)),
            f("target_gene_id", "靶基因ID", "VARCHAR(64)", ("mirna_target", "target_gene_id"), foreign=True, example="ENSSSCG000000001", aliases=("gene_id",)),
            f("target_gene_name", "靶基因名称", "VARCHAR(128)", ("mirna_target", "target_gene_name"), example="IGF2", aliases=("gene_name",)),
            f("evidence", "证据", "TEXT", ("mirna_target", "evidence"), example="prediction;validated"),
            f("experiments", "实验", "TEXT", ("mirna_target", "experiments"), example="luciferase reporter"),
        ],
    },
    "network_nodes": {
        "name": "网络节点数据",
        "description": "调控网络节点。node_type 必须使用规定枚举。",
        "tables": [table("network_nodes", ("node_id", "node_name", "node_type", "entity_id"), ("node_id",))],
        "scope_options": ["all", "tissue_id", "node_type", "node_id"],
        "bed_fields": ["chr", "start_pos", "end_pos", "node_id", "score", "strand", "node_name", "node_type", "entity_id", "tissue_id", "description"],
        "coordinates": [("start_pos", "end_pos")],
        "enums": {"node_type": NETWORK_NODE_TYPES},
        "foreign_keys": [("tissue_id", "tissue_info", "tissue_id", False)],
        "fields": [
            f("node_id", "节点ID", "VARCHAR(128)", ("network_nodes", "node_id"), required=True, primary=True, example="NODE001", aliases=("id",)),
            f("node_name", "节点名称", "VARCHAR(128)", ("network_nodes", "node_name"), required=True, example="PPARG", aliases=("name", "label")),
            f("node_type", "节点类型", "ENUM", ("network_nodes", "node_type"), required=True, example="TF", aliases=("type",)),
            f("entity_id", "实体ID", "VARCHAR(128)", ("network_nodes", "entity_id"), required=True, example="ENSSSCG000000001"),
            f("tissue_id", "组织ID", "VARCHAR(32)", ("network_nodes", "tissue_id"), foreign=True, example="TIS001"),
            f("chr", "染色体", "VARCHAR(16)", ("network_nodes", "chr"), example="chr2", aliases=("chrom",)),
            f("start_pos", "起始位置", "INT", ("network_nodes", "start_pos"), example="1486200", aliases=("start",)),
            f("end_pos", "终止位置", "INT", ("network_nodes", "end_pos"), example="1519800", aliases=("end",)),
            f("description", "说明", "TEXT", ("network_nodes", "description"), example="Candidate regulatory node"),
            f("score", "BED评分（辅助）", "DOUBLE", example="0"),
            f("strand", "BED链方向（辅助）", "CHAR(1)", example="."),
        ],
    },
    "network_edges": {
        "name": "网络边数据",
        "description": "调控网络关系；source/target 节点必须先存在。",
        "tables": [table("network_edges", ("edge_id", "source_node_id", "target_node_id", "source_type", "target_type", "edge_type"), ("edge_id",))],
        "scope_options": ["all", "tissue_id", "edge_type", "edge_id"],
        "bed_fields": [],
        "enums": {"edge_type": NETWORK_EDGE_TYPES},
        "foreign_keys": [("source_node_id", "network_nodes", "node_id", True), ("target_node_id", "network_nodes", "node_id", True), ("tissue_id", "tissue_info", "tissue_id", False)],
        "fields": [
            f("edge_id", "边ID", "VARCHAR(128)", ("network_edges", "edge_id"), required=True, primary=True, example="EDGE001", aliases=("id",)),
            f("tissue_id", "组织ID", "VARCHAR(32)", ("network_edges", "tissue_id"), foreign=True, example="TIS001"),
            f("source_node_id", "来源节点ID", "VARCHAR(128)", ("network_edges", "source_node_id"), required=True, foreign=True, example="NODE001", aliases=("source",)),
            f("target_node_id", "目标节点ID", "VARCHAR(128)", ("network_edges", "target_node_id"), required=True, foreign=True, example="NODE002", aliases=("target",)),
            f("source_type", "来源节点类型", "VARCHAR(32)", ("network_edges", "source_type"), required=True, example="Enhancer"),
            f("target_type", "目标节点类型", "VARCHAR(32)", ("network_edges", "target_type"), required=True, example="Gene"),
            f("edge_type", "关系类型", "ENUM", ("network_edges", "edge_type"), required=True, example="Enhancer-Transcript", aliases=("type",)),
            f("score", "评分", "DECIMAL(18,6)", ("network_edges", "score"), example="0.86"),
            f("confidence", "置信度", "DECIMAL(12,6)", ("network_edges", "confidence"), example="0.92"),
            f("p_value", "P值", "DOUBLE", ("network_edges", "p_value"), example="0.001"),
            f("q_value", "Q值", "DOUBLE", ("network_edges", "q_value"), example="0.01"),
            f("evidence_type", "证据类型", "VARCHAR(128)", ("network_edges", "evidence_type"), example="correlation"),
            f("method", "方法", "VARCHAR(128)", ("network_edges", "method"), example="ABC"),
            f("method_version", "方法版本", "VARCHAR(64)", ("network_edges", "method_version"), example="1.0"),
        ],
    },
}


def data_types() -> list[dict[str, Any]]:
    return [
        {
            "key": key,
            "name": DATA_TYPE_ENGLISH[key][0],
            "target_table": ",".join(item["name"] for item in spec["tables"]),
            "description": DATA_TYPE_ENGLISH[key][1],
            "scope_options": spec["scope_options"],
        }
        for key, spec in IMPORT_SPECS.items()
    ]


def get_spec(data_type: str) -> dict[str, Any] | None:
    return IMPORT_SPECS.get(data_type)


def field_by_name(data_type: str) -> dict[str, dict[str, Any]]:
    spec = IMPORT_SPECS[data_type]
    return {item["field_name"]: item for item in spec["fields"]}


def alias_map(data_type: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in IMPORT_SPECS[data_type]["fields"]:
        canonical = item["field_name"]
        result[canonical.lower()] = canonical
        for alias in item.get("aliases", []):
            result.setdefault(alias.lower(), canonical)
    return result
