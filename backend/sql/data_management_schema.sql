-- 猪增强子调控数据库：数据管理中心
-- 仅新增 data_* 表与数据管理权限，不删除、不重建、不修改任何正式业务表。
USE pig_enhancer_db;
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS data_import_files (
  file_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '文件ID',
  original_filename VARCHAR(255) NOT NULL COMMENT '原始文件名',
  stored_filename VARCHAR(255) NOT NULL COMMENT 'UUID存储文件名',
  file_path VARCHAR(500) NOT NULL COMMENT '服务器存储路径',
  file_format ENUM('csv','tsv','bed','json') NOT NULL COMMENT '文件格式',
  file_size BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '文件大小（字节）',
  file_md5 VARCHAR(64) NOT NULL COMMENT '文件MD5摘要',
  uploaded_by BIGINT UNSIGNED NOT NULL COMMENT '上传人ID',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP COMMENT '上传时间',
  PRIMARY KEY (file_id),
  KEY idx_data_import_files_md5 (file_md5),
  KEY idx_data_import_files_uploader (uploaded_by),
  KEY idx_data_import_files_created (created_at),
  CONSTRAINT fk_data_import_files_uploader FOREIGN KEY (uploaded_by) REFERENCES auth_users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据导入文件记录表';

CREATE TABLE IF NOT EXISTS data_import_jobs (
  job_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '导入任务ID',
  job_name VARCHAR(255) NOT NULL COMMENT '任务名称',
  data_type VARCHAR(64) NOT NULL COMMENT '数据类型',
  target_table VARCHAR(128) NOT NULL COMMENT '目标业务表，仅作记录',
  update_mode ENUM('append','upsert','replace_scope','full_replace') NOT NULL COMMENT '更新方式',
  update_scope_type VARCHAR(64) NULL COMMENT '更新范围类型',
  update_scope_value VARCHAR(255) NULL COMMENT '更新范围值',
  file_id BIGINT UNSIGNED NULL COMMENT '上传文件ID',
  total_rows INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '总行数',
  valid_rows INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '有效行数',
  error_rows INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '错误行数',
  imported_rows INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '实际写入记录数（跨目标表汇总）',
  skipped_rows INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '跳过记录数',
  field_mapping JSON NULL COMMENT '上传字段到白名单字段的映射',
  validation_summary JSON NULL COMMENT '校验摘要',
  status ENUM('uploaded','validating','validated','validation_failed','pending_confirm','importing','completed','failed','cancelled') NOT NULL DEFAULT 'uploaded' COMMENT '任务状态',
  created_by BIGINT UNSIGNED NOT NULL COMMENT '创建人ID',
  confirmed_by BIGINT UNSIGNED NULL COMMENT '确认人ID',
  started_at DATETIME NULL COMMENT '开始时间',
  finished_at DATETIME NULL COMMENT '完成时间',
  message TEXT NULL COMMENT '任务消息',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (job_id),
  KEY idx_data_import_jobs_type (data_type),
  KEY idx_data_import_jobs_status (status),
  KEY idx_data_import_jobs_creator (created_by),
  KEY idx_data_import_jobs_created (created_at),
  KEY idx_data_import_jobs_file (file_id),
  CONSTRAINT fk_data_import_jobs_file FOREIGN KEY (file_id) REFERENCES data_import_files (file_id),
  CONSTRAINT fk_data_import_jobs_creator FOREIGN KEY (created_by) REFERENCES auth_users (user_id),
  CONSTRAINT fk_data_import_jobs_confirmer FOREIGN KEY (confirmed_by) REFERENCES auth_users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据导入任务表';

CREATE TABLE IF NOT EXISTS data_import_errors (
  error_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '错误ID',
  job_id BIGINT UNSIGNED NOT NULL COMMENT '任务ID',
  `row_number` INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '文件行号，0表示表头',
  field_name VARCHAR(128) NULL COMMENT '字段名',
  error_type VARCHAR(128) NOT NULL COMMENT '错误类型',
  error_message TEXT NOT NULL COMMENT '错误信息',
  raw_value TEXT NULL COMMENT '原始值',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (error_id),
  KEY idx_data_import_errors_job (job_id),
  KEY idx_data_import_errors_type (error_type),
  KEY idx_data_import_errors_row (`row_number`),
  CONSTRAINT fk_data_import_errors_job FOREIGN KEY (job_id) REFERENCES data_import_jobs (job_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据导入错误记录表';

CREATE TABLE IF NOT EXISTS data_versions (
  version_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '版本ID',
  version_no VARCHAR(64) NOT NULL COMMENT '版本号',
  data_type VARCHAR(64) NOT NULL COMMENT '数据类型',
  target_tables TEXT NOT NULL COMMENT '影响表列表',
  update_mode VARCHAR(64) NOT NULL COMMENT '更新方式',
  update_scope_type VARCHAR(64) NULL COMMENT '更新范围类型',
  update_scope_value VARCHAR(255) NULL COMMENT '更新范围值',
  inserted_rows INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '实际新增记录数',
  updated_rows INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '实际更新记录数',
  deleted_rows INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '实际删除记录数',
  is_current TINYINT NOT NULL DEFAULT 0 COMMENT '是否当前版本',
  job_id BIGINT UNSIGNED NULL COMMENT '来源任务ID',
  created_by BIGINT UNSIGNED NOT NULL COMMENT '创建人ID',
  description TEXT NULL COMMENT '版本说明',
  state VARCHAR(32) NOT NULL DEFAULT 'active' COMMENT 'active/rolled_back/rollback',
  rollback_of_version_id BIGINT UNSIGNED NULL COMMENT '回滚版本对应的原版本ID',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (version_id),
  UNIQUE KEY uk_data_versions_no_type (version_no, data_type),
  KEY idx_data_versions_type (data_type),
  KEY idx_data_versions_job (job_id),
  KEY idx_data_versions_creator (created_by),
  CONSTRAINT fk_data_versions_job FOREIGN KEY (job_id) REFERENCES data_import_jobs (job_id),
  CONSTRAINT fk_data_versions_creator FOREIGN KEY (created_by) REFERENCES auth_users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据版本记录表';

CREATE TABLE IF NOT EXISTS data_change_logs (
  change_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '变更ID',
  version_id BIGINT UNSIGNED NULL COMMENT '版本ID',
  job_id BIGINT UNSIGNED NULL COMMENT '任务ID',
  target_table VARCHAR(128) NOT NULL COMMENT '目标表',
  primary_key_value VARCHAR(255) NULL COMMENT '主键值',
  change_type ENUM('insert','update','delete') NOT NULL COMMENT '变更类型',
  old_value JSON NULL COMMENT '变更前数据',
  new_value JSON NULL COMMENT '变更后数据',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (change_id),
  KEY idx_data_change_logs_version (version_id),
  KEY idx_data_change_logs_job (job_id),
  KEY idx_data_change_logs_table (target_table),
  CONSTRAINT fk_data_change_logs_version FOREIGN KEY (version_id) REFERENCES data_versions (version_id),
  CONSTRAINT fk_data_change_logs_job FOREIGN KEY (job_id) REFERENCES data_import_jobs (job_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据变更日志表';

CREATE TABLE IF NOT EXISTS data_import_backups (
  backup_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '备份ID',
  job_id BIGINT UNSIGNED NOT NULL COMMENT '来源任务ID',
  version_id BIGINT UNSIGNED NULL COMMENT '来源版本ID',
  file_path VARCHAR(500) NOT NULL COMMENT 'gzip JSON 备份文件路径',
  file_sha256 VARCHAR(64) NOT NULL COMMENT '备份文件SHA256',
  row_count INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '备份记录数',
  status VARCHAR(32) NOT NULL DEFAULT 'active' COMMENT 'active/rolled_back',
  created_by BIGINT UNSIGNED NOT NULL COMMENT '创建人',
  rolled_back_by BIGINT UNSIGNED NULL COMMENT '回滚执行人',
  rolled_back_at DATETIME NULL COMMENT '回滚时间',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (backup_id),
  UNIQUE KEY uk_data_import_backups_job (job_id),
  KEY idx_data_import_backups_version (version_id),
  CONSTRAINT fk_data_import_backups_job FOREIGN KEY (job_id) REFERENCES data_import_jobs (job_id),
  CONSTRAINT fk_data_import_backups_version FOREIGN KEY (version_id) REFERENCES data_versions (version_id),
  CONSTRAINT fk_data_import_backups_creator FOREIGN KEY (created_by) REFERENCES auth_users (user_id),
  CONSTRAINT fk_data_import_backups_rollback_user FOREIGN KEY (rolled_back_by) REFERENCES auth_users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='业务表事务导入备份';

CREATE TABLE IF NOT EXISTS data_table_templates (
  template_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '模板字段ID',
  data_type VARCHAR(64) NOT NULL COMMENT '数据类型',
  target_table VARCHAR(128) NOT NULL COMMENT '目标表',
  field_name VARCHAR(128) NOT NULL COMMENT '字段名',
  field_name_cn VARCHAR(128) NOT NULL COMMENT '字段中文名',
  data_type_sql VARCHAR(255) NOT NULL COMMENT '建议SQL数据类型',
  is_required TINYINT NOT NULL DEFAULT 0 COMMENT '是否必填',
  is_primary_key TINYINT NOT NULL DEFAULT 0 COMMENT '是否主键',
  is_foreign_key TINYINT NOT NULL DEFAULT 0 COMMENT '是否外键',
  example_value VARCHAR(255) NULL COMMENT '示例值',
  description TEXT NULL COMMENT '字段说明',
  sort_order INT NOT NULL DEFAULT 0 COMMENT '排序',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (template_id),
  UNIQUE KEY uk_data_table_templates_field (data_type, field_name),
  KEY idx_data_table_templates_type (data_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据上传字段模板表';

CREATE TABLE IF NOT EXISTS data_dictionary (
  dict_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '字典ID',
  module_name VARCHAR(128) NOT NULL COMMENT '模块名称',
  table_name VARCHAR(128) NOT NULL COMMENT '表名',
  table_name_cn VARCHAR(128) NOT NULL COMMENT '表中文名',
  field_name VARCHAR(128) NOT NULL COMMENT '字段名',
  field_name_cn VARCHAR(128) NOT NULL COMMENT '字段中文名',
  data_type_sql VARCHAR(255) NOT NULL COMMENT 'SQL数据类型',
  is_primary_key TINYINT NOT NULL DEFAULT 0 COMMENT '是否主键',
  is_foreign_key TINYINT NOT NULL DEFAULT 0 COMMENT '是否外键',
  is_required TINYINT NOT NULL DEFAULT 0 COMMENT '是否必填',
  example_value VARCHAR(255) NULL COMMENT '示例值',
  description TEXT NULL COMMENT '说明',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (dict_id),
  UNIQUE KEY uk_data_dictionary_field (table_name, field_name),
  KEY idx_data_dictionary_module (module_name),
  KEY idx_data_dictionary_table (table_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据库字段字典表';

INSERT INTO auth_permissions (permission_code, permission_name, module_code, module_name, description) VALUES
('data:upload','上传与校验数据','data_management','数据管理','上传文件、预览、校验并提交任务'),
('data:job:view','查看导入任务','data_management','数据管理','查看有权限的导入任务和错误'),
('data:confirm','确认正式入库','data_management','数据管理','管理员确认任务、事务写入业务表并生成版本'),
('data:version','管理数据版本','data_management','数据管理','查看和维护数据版本')
ON DUPLICATE KEY UPDATE permission_name=VALUES(permission_name), module_code=VALUES(module_code), module_name=VALUES(module_name), description=VALUES(description);

INSERT IGNORE INTO auth_role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM auth_roles r CROSS JOIN auth_permissions p
WHERE r.role_code IN ('super_admin','admin') AND p.module_code='data_management';

INSERT IGNORE INTO auth_role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM auth_roles r CROSS JOIN auth_permissions p
WHERE r.role_code='teacher' AND p.permission_code IN ('data:upload','data:job:view');

INSERT INTO data_table_templates
(data_type,target_table,field_name,field_name_cn,data_type_sql,is_required,is_primary_key,is_foreign_key,example_value,description,sort_order) VALUES
('enhancer_basic','enhancer','enh_id','增强子ID','VARCHAR(64)',1,1,0,'PERE000001','增强子唯一标识',1),
('enhancer_basic','enhancer','chr','染色体','VARCHAR(32)',1,0,0,'chr1','染色体名称',2),
('enhancer_basic','enhancer','start_pos','起始位置','INT',1,0,0,'100000','0-based 起始坐标',3),
('enhancer_basic','enhancer','end_pos','终止位置','INT',1,0,0,'101000','终止坐标，必须大于起始坐标',4),
('enhancer_basic','enhancer','genome_region','基因组区域','VARCHAR(64)',0,0,0,'intergenic','区域分类',5),
('enhancer_basic','enhancer','conservation_score','保守性评分','DECIMAL',0,0,0,'0.82','保守性评分',6),
('enhancer_basic','enhancer','genome_version','基因组版本','VARCHAR(64)',0,0,0,'Sscrofa11.1','参考基因组版本',7),
('enhancer_erna','enhancer_erna','enh_id','增强子ID','VARCHAR(64)',1,1,1,'PERE000001','关联增强子',1),
('enhancer_erna','enhancer_erna','tissue_id','组织ID','VARCHAR(64)',1,1,1,'TIS001','关联组织',2),
('enhancer_erna','enhancer_erna','expression_level','表达量','DECIMAL',1,0,0,'12.5','eRNA表达水平',3),
('enhancer_erna','enhancer_erna','tissue','组织名称','VARCHAR(128)',0,0,0,'骨骼肌','组织名称',4),
('enhancer_erna','enhancer_erna','expression_type','表达类型','VARCHAR(64)',0,0,0,'TPM','表达量单位或类型',5),
('enhancer_erna','enhancer_erna','confidence_score','置信度','DECIMAL',0,0,0,'0.95','证据置信度',6),
('gene_transcript','gene,transcript','gene_id','基因ID','VARCHAR(64)',1,1,0,'ENSSSCG000000001','基因唯一标识',1),
('gene_transcript','gene,transcript','gene_chr','基因染色体','VARCHAR(32)',1,0,0,'chr2','基因所在染色体',2),
('gene_transcript','gene,transcript','gene_start','基因起始位置','INT',1,0,0,'1486200','基因起始坐标',3),
('gene_transcript','gene,transcript','gene_end','基因终止位置','INT',1,0,0,'1519800','基因终止坐标',4),
('gene_transcript','gene,transcript','gene_name','基因名称','VARCHAR(128)',0,0,0,'IGF2','基因符号',5),
('gene_transcript','gene,transcript','transcript_id','转录本ID','VARCHAR(64)',0,0,0,'ENSST000001','转录本标识',6),
('network_edges','network_edges','edge_id','网络边ID','VARCHAR(64)',1,1,0,'EDGE000001','边唯一标识',1),
('network_edges','network_edges','source_node_id','来源节点ID','VARCHAR(64)',1,0,1,'NODE001','来源节点',2),
('network_edges','network_edges','target_node_id','目标节点ID','VARCHAR(64)',1,0,1,'NODE002','目标节点',3),
('network_edges','network_edges','edge_type','关系类型','VARCHAR(64)',1,0,0,'enhancer_gene','允许的调控关系类型',4),
('network_edges','network_edges','tissue_id','组织ID','VARCHAR(64)',0,0,1,'TIS001','组织范围',5),
('network_edges','network_edges','score','评分','DECIMAL',0,0,0,'0.86','关系评分',6),
('network_edges','network_edges','confidence','置信度','DECIMAL',0,0,0,'0.92','关系置信度',7)
ON DUPLICATE KEY UPDATE field_name_cn=VALUES(field_name_cn),data_type_sql=VALUES(data_type_sql),is_required=VALUES(is_required),is_primary_key=VALUES(is_primary_key),is_foreign_key=VALUES(is_foreign_key),example_value=VALUES(example_value),description=VALUES(description),sort_order=VALUES(sort_order);

INSERT INTO data_dictionary
(module_name,table_name,table_name_cn,field_name,field_name_cn,data_type_sql,is_primary_key,is_foreign_key,is_required,example_value,description)
SELECT '数据管理模板', target_table, target_table, field_name, field_name_cn, data_type_sql,
       is_primary_key, is_foreign_key, is_required, example_value, description
FROM data_table_templates
WHERE target_table NOT LIKE '%,%'
ON DUPLICATE KEY UPDATE field_name_cn=VALUES(field_name_cn),data_type_sql=VALUES(data_type_sql),is_primary_key=VALUES(is_primary_key),is_foreign_key=VALUES(is_foreign_key),is_required=VALUES(is_required),example_value=VALUES(example_value),description=VALUES(description);
