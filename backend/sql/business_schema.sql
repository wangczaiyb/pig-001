-- 猪增强子调控数据库：科研业务表结构快照
-- 由 scripts/export_business_schema.py 从当前数据库生成，只包含表结构，不含数据。
-- 目标数据库：pig_enhancer_db；业务表数量：24。

USE `pig_enhancer_db`;
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS=0;

CREATE TABLE IF NOT EXISTS `cpg_island` (
  `cpg_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `chr` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL,
  `start_pos` int unsigned NOT NULL,
  `end_pos` int unsigned NOT NULL,
  `cg_number` int unsigned DEFAULT NULL,
  `length_bp` int unsigned DEFAULT NULL,
  `cpg_density` decimal(12,4) DEFAULT NULL,
  `gc_content` decimal(12,4) DEFAULT NULL,
  `cpg_oe_ratio` decimal(12,4) DEFAULT NULL,
  `methylation_score` decimal(12,4) DEFAULT NULL,
  `quality_score` decimal(12,4) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`cpg_id`),
  UNIQUE KEY `uk_cpg_region` (`chr`,`start_pos`,`end_pos`),
  KEY `idx_cpg_region` (`chr`,`start_pos`,`end_pos`),
  KEY `idx_cpg_quality` (`quality_score`),
  CONSTRAINT `cpg_island_chk_1` CHECK ((`start_pos` < `end_pos`))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='CpG岛表';

CREATE TABLE IF NOT EXISTS `enhancer` (
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '增强子ID，如ssc1:31252-31646',
  `chr` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL,
  `start_pos` int unsigned NOT NULL,
  `end_pos` int unsigned NOT NULL,
  `length` int unsigned GENERATED ALWAYS AS ((`end_pos` - `start_pos`)) STORED,
  `genome_region` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `conservation_score` decimal(18,10) DEFAULT NULL,
  `genome_version` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT 'Sus_scrofa_11.1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`enh_id`),
  KEY `idx_enh_region` (`chr`,`start_pos`,`end_pos`),
  KEY `idx_enh_type` (`genome_region`),
  KEY `idx_enh_cons` (`conservation_score`),
  CONSTRAINT `enhancer_chk_1` CHECK ((`start_pos` < `end_pos`))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='增强子去重主表';

CREATE TABLE IF NOT EXISTS `enhancer_cpg` (
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cpg_id` bigint unsigned NOT NULL,
  `distance` int DEFAULT NULL,
  `overlap_bp` int unsigned DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`enh_id`,`cpg_id`),
  KEY `idx_ec_cpg` (`cpg_id`),
  CONSTRAINT `fk_ec_cpg` FOREIGN KEY (`cpg_id`) REFERENCES `cpg_island` (`cpg_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_ec_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='增强子-CpG岛关联表';

CREATE TABLE IF NOT EXISTS `enhancer_epigenomic` (
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `h3k27ac_start` int unsigned DEFAULT NULL,
  `h3k27ac_end` int unsigned DEFAULT NULL,
  `h3k4me1_start` int unsigned DEFAULT NULL,
  `h3k4me1_end` int unsigned DEFAULT NULL,
  `h3k4me3_start` int unsigned DEFAULT NULL,
  `h3k4me3_end` int unsigned DEFAULT NULL,
  `atac_start` int unsigned DEFAULT NULL,
  `atac_end` int unsigned DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`enh_id`),
  KEY `idx_epi_h3k27ac` (`h3k27ac_start`,`h3k27ac_end`),
  KEY `idx_epi_atac` (`atac_start`,`atac_end`),
  CONSTRAINT `fk_epi_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='增强子表观组学信号表';

CREATE TABLE IF NOT EXISTS `enhancer_erna` (
  `erna_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `tissue_id` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `tissue` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `expression_level` decimal(18,6) DEFAULT NULL,
  `expression_type` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT 'TPM',
  `confidence_score` decimal(12,6) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`erna_id`),
  UNIQUE KEY `uk_enh_tissue_exprtype` (`enh_id`,`tissue_id`,`expression_type`),
  KEY `idx_erna_enh` (`enh_id`),
  KEY `idx_erna_tissue` (`tissue_id`),
  KEY `idx_erna_expression` (`expression_level`),
  KEY `idx_erna_confidence` (`confidence_score`),
  CONSTRAINT `fk_erna_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_erna_tissue` FOREIGN KEY (`tissue_id`) REFERENCES `tissue_info` (`tissue_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='eRNA组织表达明细表';

CREATE TABLE IF NOT EXISTS `enhancer_snp` (
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `snp_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `distance` int DEFAULT NULL,
  `overlap_flag` tinyint DEFAULT '0',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`enh_id`,`snp_id`),
  KEY `idx_es_snp` (`snp_id`),
  CONSTRAINT `fk_es_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_es_snp` FOREIGN KEY (`snp_id`) REFERENCES `snp` (`snp_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `enhancer_snp_chk_1` CHECK ((`overlap_flag` in (0,1)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='增强子-SNP关联表';

CREATE TABLE IF NOT EXISTS `enhancer_super` (
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `super_id` bigint unsigned NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`enh_id`,`super_id`),
  KEY `idx_esuper_super` (`super_id`),
  CONSTRAINT `fk_esuper_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_esuper_super` FOREIGN KEY (`super_id`) REFERENCES `super_enhancer` (`super_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='增强子-超级增强子关联表';

CREATE TABLE IF NOT EXISTS `enhancer_te` (
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `te_id` bigint unsigned NOT NULL,
  `overlap_bp` int unsigned DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`enh_id`,`te_id`),
  KEY `idx_ete_te` (`te_id`),
  CONSTRAINT `fk_ete_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_ete_te` FOREIGN KEY (`te_id`) REFERENCES `transposable_element` (`te_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='增强子-转座子关联表';

CREATE TABLE IF NOT EXISTS `enhancer_tissue` (
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `active_tissues` text COLLATE utf8mb4_unicode_ci,
  `tsi` decimal(12,6) DEFAULT NULL,
  `num_tissues_present` int unsigned DEFAULT NULL,
  `category` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`enh_id`),
  KEY `idx_etissue_tsi` (`tsi`),
  KEY `idx_etissue_num` (`num_tissues_present`),
  KEY `idx_etissue_category` (`category`),
  CONSTRAINT `fk_etissue_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='增强子组织特异性汇总表';

CREATE TABLE IF NOT EXISTS `enhancer_transcript` (
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `transcript_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `distance_to_tss` int DEFAULT NULL,
  `relation_score` decimal(12,6) DEFAULT NULL,
  `evidence_type` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`enh_id`,`transcript_id`),
  KEY `idx_et_transcript` (`transcript_id`),
  KEY `idx_et_distance` (`distance_to_tss`),
  CONSTRAINT `fk_et_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_et_tx` FOREIGN KEY (`transcript_id`) REFERENCES `transcript` (`transcript_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='增强子-转录本关联表';

CREATE TABLE IF NOT EXISTS `eqtl` (
  `eqtl_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `enh_chr` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL,
  `enh_start` int unsigned NOT NULL,
  `enh_end` int unsigned NOT NULL,
  `tissue_id` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `tissue` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `eqtl_type` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `variant_chr` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL,
  `variant_start` int unsigned NOT NULL,
  `variant_end` int unsigned NOT NULL,
  `gene_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `snp_id` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `distance_to_tss` int DEFAULT NULL,
  `beta` decimal(18,10) DEFAULT NULL,
  `sample_count` int unsigned DEFAULT NULL,
  `genotype_count` int unsigned DEFAULT NULL,
  `p_value` double DEFAULT NULL,
  `fdr_p_value` double DEFAULT NULL,
  `standard_error` decimal(18,10) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`eqtl_id`),
  KEY `idx_eqtl_enh_region` (`enh_chr`,`enh_start`,`enh_end`),
  KEY `idx_eqtl_variant` (`variant_chr`,`variant_start`,`variant_end`),
  KEY `idx_eqtl_gene` (`gene_id`),
  KEY `idx_eqtl_snp` (`snp_id`),
  KEY `idx_eqtl_tissue` (`tissue_id`),
  KEY `idx_eqtl_pvalue` (`p_value`),
  KEY `fk_eqtl_enh` (`enh_id`),
  CONSTRAINT `fk_eqtl_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_eqtl_gene` FOREIGN KEY (`gene_id`) REFERENCES `gene` (`gene_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_eqtl_tissue` FOREIGN KEY (`tissue_id`) REFERENCES `tissue_info` (`tissue_id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `eqtl_chk_1` CHECK ((`enh_start` < `enh_end`)),
  CONSTRAINT `eqtl_chk_2` CHECK ((`variant_start` <= `variant_end`))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='eQTL注释表';

CREATE TABLE IF NOT EXISTS `expression` (
  `expression_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `srr_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `gene_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `expression_level` decimal(18,6) DEFAULT NULL,
  `expression_type` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT 'TPM',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`expression_id`),
  UNIQUE KEY `uk_expr_sample_gene_type` (`srr_id`,`gene_id`,`expression_type`),
  KEY `idx_expr_gene` (`gene_id`),
  KEY `idx_expr_sample` (`srr_id`),
  KEY `idx_expr_level` (`expression_level`),
  CONSTRAINT `fk_expr_gene` FOREIGN KEY (`gene_id`) REFERENCES `gene` (`gene_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_expr_sample` FOREIGN KEY (`srr_id`) REFERENCES `sample` (`srr_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='基因表达量表';

CREATE TABLE IF NOT EXISTS `gene` (
  `gene_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `gene_name` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `gene_chr` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL,
  `gene_start` int unsigned NOT NULL,
  `gene_end` int unsigned NOT NULL,
  `gene_length` int unsigned GENERATED ALWAYS AS (((`gene_end` - `gene_start`) + 1)) STORED,
  `gene_strand` tinyint NOT NULL COMMENT '兼容老师数据1/2',
  `gene_type` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `genome_version` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT 'Sus_scrofa_11.1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`gene_id`),
  KEY `idx_gene_region` (`gene_chr`,`gene_start`,`gene_end`),
  KEY `idx_gene_name` (`gene_name`),
  CONSTRAINT `gene_chk_1` CHECK ((`gene_start` < `gene_end`)),
  CONSTRAINT `gene_chk_2` CHECK ((`gene_strand` in (1,2)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='基因注释表';

CREATE TABLE IF NOT EXISTS `mirna_target` (
  `mirna_target_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `mirna` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `target_transcript` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `target_gene_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `target_gene_name` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `evidence` text COLLATE utf8mb4_unicode_ci,
  `experiments` text COLLATE utf8mb4_unicode_ci,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`mirna_target_id`),
  KEY `idx_mirna` (`mirna`),
  KEY `idx_mirna_tx` (`target_transcript`),
  KEY `idx_mirna_gene` (`target_gene_id`),
  CONSTRAINT `fk_mirna_gene` FOREIGN KEY (`target_gene_id`) REFERENCES `gene` (`gene_id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_mirna_tx` FOREIGN KEY (`target_transcript`) REFERENCES `transcript` (`transcript_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='miRNA靶基因表';

CREATE TABLE IF NOT EXISTS `network_edges` (
  `edge_id` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `tissue_id` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `source_node_id` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `target_node_id` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `source_type` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `target_type` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `edge_type` enum('TF-eRNA','eRNA-Gene','TF-Gene','Enhancer-Transcript','Enhancer-SNP','Enhancer-CpG','Enhancer-TE','Enhancer-Super') COLLATE utf8mb4_unicode_ci NOT NULL,
  `score` decimal(18,6) DEFAULT NULL,
  `confidence` decimal(12,6) DEFAULT NULL,
  `p_value` double DEFAULT NULL,
  `q_value` double DEFAULT NULL,
  `evidence_type` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `method` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `method_version` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`edge_id`),
  KEY `idx_edge_tissue` (`tissue_id`),
  KEY `idx_edge_source` (`source_node_id`),
  KEY `idx_edge_target` (`target_node_id`),
  KEY `idx_edge_type` (`edge_type`),
  KEY `idx_edge_score` (`score`),
  KEY `idx_edge_confidence` (`confidence`),
  KEY `idx_edge_source_tissue` (`source_node_id`,`tissue_id`),
  KEY `idx_edge_target_tissue` (`target_node_id`,`tissue_id`),
  KEY `idx_edge_query_fast` (`tissue_id`,`edge_type`,`confidence`,`score`),
  CONSTRAINT `fk_edge_source` FOREIGN KEY (`source_node_id`) REFERENCES `network_nodes` (`node_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_edge_target` FOREIGN KEY (`target_node_id`) REFERENCES `network_nodes` (`node_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_edge_tissue` FOREIGN KEY (`tissue_id`) REFERENCES `tissue_info` (`tissue_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='网络边表';

CREATE TABLE IF NOT EXISTS `network_nodes` (
  `node_id` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `node_name` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `node_type` enum('TF','eRNA','Gene','Enhancer','Transcript','SNP') COLLATE utf8mb4_unicode_ci NOT NULL,
  `entity_id` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `tissue_id` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `chr` varchar(16) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `start_pos` int unsigned DEFAULT NULL,
  `end_pos` int unsigned DEFAULT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`node_id`),
  KEY `idx_node_type` (`node_type`),
  KEY `idx_node_entity` (`entity_id`),
  KEY `idx_node_tissue` (`tissue_id`),
  KEY `idx_node_name` (`node_name`),
  KEY `idx_node_region` (`chr`,`start_pos`,`end_pos`),
  CONSTRAINT `fk_node_tissue` FOREIGN KEY (`tissue_id`) REFERENCES `tissue_info` (`tissue_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='网络节点表';

CREATE TABLE IF NOT EXISTS `sample` (
  `srr_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `tissue_id` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `tissue` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `bioproject` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `biosample` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`srr_id`),
  KEY `idx_sample_tissue` (`tissue_id`),
  KEY `idx_sample_project` (`bioproject`),
  KEY `idx_sample_biosample` (`biosample`),
  CONSTRAINT `fk_sample_tissue` FOREIGN KEY (`tissue_id`) REFERENCES `tissue_info` (`tissue_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='样本信息表';

CREATE TABLE IF NOT EXISTS `sample_peak` (
  `peak_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `srr_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `peaks_chr` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL,
  `peaks_start` int unsigned NOT NULL,
  `peaks_end` int unsigned NOT NULL,
  `q_value` double DEFAULT NULL,
  `bioproject` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `biosample` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`peak_id`),
  KEY `idx_peak_srr` (`srr_id`),
  KEY `idx_peak_region` (`peaks_chr`,`peaks_start`,`peaks_end`),
  KEY `idx_peak_qvalue` (`q_value`),
  CONSTRAINT `fk_peak_sample` FOREIGN KEY (`srr_id`) REFERENCES `sample` (`srr_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `sample_peak_chk_1` CHECK ((`peaks_start` < `peaks_end`))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='样本峰值表';

CREATE TABLE IF NOT EXISTS `snp` (
  `snp_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `chr` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pos` int unsigned NOT NULL,
  `trait` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `primary_category` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `secondary_category` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`snp_id`),
  KEY `idx_snp_pos` (`chr`,`pos`),
  KEY `idx_snp_trait` (`trait`),
  KEY `idx_snp_category` (`primary_category`,`secondary_category`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='SNP位点表';

CREATE TABLE IF NOT EXISTS `super_enhancer` (
  `super_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `super_chr` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL,
  `super_start` int unsigned NOT NULL,
  `super_end` int unsigned NOT NULL,
  `tissue_id` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `score` decimal(12,6) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`super_id`),
  UNIQUE KEY `uk_super_region_tissue` (`super_chr`,`super_start`,`super_end`,`tissue_id`),
  KEY `idx_super_region` (`super_chr`,`super_start`,`super_end`),
  KEY `idx_super_tissue` (`tissue_id`),
  CONSTRAINT `fk_super_tissue` FOREIGN KEY (`tissue_id`) REFERENCES `tissue_info` (`tissue_id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `super_enhancer_chk_1` CHECK ((`super_start` < `super_end`))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='超级增强子表';

CREATE TABLE IF NOT EXISTS `tfbs` (
  `tfbs_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `enh_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `motif_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `motif_name` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `strand` char(1) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `score` decimal(18,6) DEFAULT NULL,
  `p_value` double DEFAULT NULL,
  `matched_sequence` varchar(512) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `chr` varchar(16) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '结合位点染色体',
  `start_pos` int DEFAULT NULL COMMENT '结合位点起始坐标',
  `end_pos` int DEFAULT NULL COMMENT '结合位点终止坐标',
  PRIMARY KEY (`tfbs_id`),
  KEY `idx_tfbs_enh` (`enh_id`),
  KEY `idx_tfbs_motif` (`motif_id`,`motif_name`),
  KEY `idx_tfbs_score` (`score`),
  KEY `idx_tfbs_pvalue` (`p_value`),
  CONSTRAINT `fk_tfbs_enh` FOREIGN KEY (`enh_id`) REFERENCES `enhancer` (`enh_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `tfbs_chk_1` CHECK (((`strand` in (_utf8mb4'+',_utf8mb4'-')) or (`strand` is null)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='TFBS/TFBM结合位点表';

CREATE TABLE IF NOT EXISTS `tissue_info` (
  `tissue_id` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '组织编号，例如T01',
  `tissue_name_en` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '组织英文名',
  `tissue_name_cn` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '组织中文名',
  `sample_count` int unsigned DEFAULT '0',
  `description` text COLLATE utf8mb4_unicode_ci,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`tissue_id`),
  UNIQUE KEY `uk_tissue_name_en` (`tissue_name_en`),
  KEY `idx_tissue_cn` (`tissue_name_cn`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='组织标准信息表';

CREATE TABLE IF NOT EXISTS `transcript` (
  `transcript_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `gene_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `transcript_name` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`transcript_id`),
  KEY `idx_transcript_gene` (`gene_id`),
  CONSTRAINT `fk_transcript_gene` FOREIGN KEY (`gene_id`) REFERENCES `gene` (`gene_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='转录本表';

CREATE TABLE IF NOT EXISTS `transposable_element` (
  `te_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `chr` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL,
  `start_pos` int unsigned NOT NULL,
  `end_pos` int unsigned NOT NULL,
  `name` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `te_type` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`te_id`),
  UNIQUE KEY `uk_te_region_name` (`chr`,`start_pos`,`end_pos`,`name`),
  KEY `idx_te_region` (`chr`,`start_pos`,`end_pos`),
  KEY `idx_te_type` (`te_type`),
  CONSTRAINT `transposable_element_chk_1` CHECK ((`start_pos` < `end_pos`))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='转座子表';

SET FOREIGN_KEY_CHECKS=1;
