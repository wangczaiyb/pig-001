-- Synthetic examples for the disposable demo. These are not research findings.
INSERT INTO tissue_info (tissue_id,tissue_name_en,sample_count,description) VALUES
('DEMO_LIVER','Liver',1,'Synthetic demonstration data'),
('DEMO_MUSCLE','Muscle',1,'Synthetic demonstration data');
INSERT INTO enhancer (enh_id,chr,start_pos,end_pos,genome_region,conservation_score) VALUES
('DEMO_ENH001','1',100000,100500,'intergenic',0.92),
('DEMO_ENH002','1',200000,200600,'intronic',0.84),
('DEMO_ENH003','2',300000,300400,'intergenic',0.76);
INSERT INTO enhancer_tissue (enh_id,active_tissues,tsi,num_tissues_present,category) VALUES
('DEMO_ENH001','Liver',0.91,1,'tissue-specific'),
('DEMO_ENH002','Liver,Muscle',0.42,2,'shared'),
('DEMO_ENH003','Muscle',0.85,1,'tissue-specific');
INSERT INTO enhancer_erna (enh_id,tissue_id,tissue,expression_level,expression_type,confidence_score) VALUES
('DEMO_ENH001','DEMO_LIVER','Liver',15.2,'TPM',0.95),
('DEMO_ENH002','DEMO_LIVER','Liver',8.1,'TPM',0.88),
('DEMO_ENH003','DEMO_MUSCLE','Muscle',12.4,'TPM',0.83);
INSERT INTO gene (gene_id,gene_name,gene_chr,gene_start,gene_end,gene_strand,gene_type) VALUES
('DEMO_GENE001','DEMO1','1',110000,115000,1,'protein_coding'),
('DEMO_GENE002','DEMO2','2',310000,315000,2,'protein_coding');
INSERT INTO transcript (transcript_id,gene_id,transcript_name) VALUES
('DEMO_TX001','DEMO_GENE001','Demo transcript 1'),
('DEMO_TX002','DEMO_GENE002','Demo transcript 2');
INSERT INTO enhancer_transcript (enh_id,transcript_id,distance_to_tss,relation_score,evidence_type) VALUES
('DEMO_ENH001','DEMO_TX001',10000,0.9,'synthetic example'),
('DEMO_ENH003','DEMO_TX002',10000,0.8,'synthetic example');
INSERT INTO sample (srr_id,tissue_id,tissue,bioproject,biosample) VALUES
('DEMO_SAMPLE001','DEMO_LIVER','Liver','DEMO_PROJECT','DEMO_BIOSAMPLE001'),
('DEMO_SAMPLE002','DEMO_MUSCLE','Muscle','DEMO_PROJECT','DEMO_BIOSAMPLE002');
INSERT INTO expression (srr_id,gene_id,expression_level,expression_type) VALUES
('DEMO_SAMPLE001','DEMO_GENE001',25.1,'TPM'),
('DEMO_SAMPLE002','DEMO_GENE002',18.3,'TPM');
INSERT INTO cpg_island (cpg_id,chr,start_pos,end_pos,cg_number,length_bp,gc_content,quality_score) VALUES
(1,'1',100100,100300,24,200,0.65,0.9);
INSERT INTO enhancer_cpg (enh_id,cpg_id,distance,overlap_bp) VALUES ('DEMO_ENH001',1,0,200);
INSERT INTO snp (snp_id,chr,pos,trait,primary_category) VALUES
('DEMO_SNP001','1',100250,'Synthetic demo trait','demonstration');
INSERT INTO enhancer_snp (enh_id,snp_id,distance,overlap_flag) VALUES ('DEMO_ENH001','DEMO_SNP001',0,1);
INSERT INTO tfbs (enh_id,motif_id,motif_name,strand,score,p_value,chr,start_pos,end_pos) VALUES
('DEMO_ENH001','DEMO_MOTIF001','DEMO_TF','+',12.5,0.001,'1',100120,100135);
INSERT INTO network_nodes (node_id,node_name,node_type,entity_id,tissue_id,description) VALUES
('DEMO_TF','Demo TF','TF','DEMO_TF','DEMO_LIVER','Synthetic demonstration node'),
('DEMO_ERNA','Demo eRNA','eRNA','DEMO_ENH001','DEMO_LIVER','Synthetic demonstration node'),
('DEMO_GENE','DEMO1','Gene','DEMO_GENE001','DEMO_LIVER','Synthetic demonstration node');
INSERT INTO network_edges (edge_id,tissue_id,source_node_id,target_node_id,source_type,target_type,edge_type,score,confidence,evidence_type) VALUES
('DEMO_EDGE001','DEMO_LIVER','DEMO_TF','DEMO_ERNA','TF','eRNA','TF-eRNA',0.92,0.95,'synthetic example'),
('DEMO_EDGE002','DEMO_LIVER','DEMO_ERNA','DEMO_GENE','eRNA','Gene','eRNA-Gene',0.87,0.9,'synthetic example');
