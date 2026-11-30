-- 猪增强子调控数据库：账户与权限模块
-- 只创建 auth_* 表，不会删除、重建或修改任何业务表。
USE pig_enhancer_db;
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS auth_users (
  user_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  username VARCHAR(64) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  real_name VARCHAR(128) NULL,
  email VARCHAR(128) NULL,
  phone VARCHAR(32) NULL,
  organization VARCHAR(255) NULL,
  user_type ENUM('admin','teacher','student','visitor') NOT NULL DEFAULT 'visitor',
  status ENUM('active','disabled','pending','locked','deleted') NOT NULL DEFAULT 'active',
  avatar_url VARCHAR(500) NULL,
  bio TEXT NULL,
  research_direction VARCHAR(255) NULL,
  failed_login_count INT UNSIGNED NOT NULL DEFAULT 0,
  locked_until DATETIME NULL,
  last_login_at DATETIME NULL,
  last_login_ip VARCHAR(64) NULL,
  password_changed_at DATETIME NULL,
  is_deleted TINYINT NOT NULL DEFAULT 0,
  created_by BIGINT UNSIGNED NULL,
  updated_by BIGINT UNSIGNED NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id),
  UNIQUE KEY uk_auth_users_username (username),
  UNIQUE KEY uk_auth_users_email (email),
  KEY idx_auth_users_real_name (real_name),
  KEY idx_auth_users_organization (organization),
  KEY idx_auth_users_user_type (user_type),
  KEY idx_auth_users_status (status),
  KEY idx_auth_users_deleted (is_deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS auth_roles (
  role_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  role_code VARCHAR(64) NOT NULL,
  role_name VARCHAR(128) NOT NULL,
  role_level INT NOT NULL DEFAULT 100,
  description TEXT NULL,
  status ENUM('active','disabled') NOT NULL DEFAULT 'active',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (role_id),
  UNIQUE KEY uk_auth_roles_code (role_code),
  KEY idx_auth_roles_level (role_level),
  KEY idx_auth_roles_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS auth_permissions (
  permission_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  permission_code VARCHAR(128) NOT NULL,
  permission_name VARCHAR(128) NOT NULL,
  module_code VARCHAR(64) NOT NULL,
  module_name VARCHAR(128) NOT NULL,
  description TEXT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (permission_id),
  UNIQUE KEY uk_auth_permissions_code (permission_code),
  KEY idx_auth_permissions_module (module_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS auth_user_roles (
  user_id BIGINT UNSIGNED NOT NULL,
  role_id BIGINT UNSIGNED NOT NULL,
  assigned_by BIGINT UNSIGNED NULL,
  assigned_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, role_id),
  KEY idx_auth_user_roles_role (role_id),
  KEY idx_auth_user_roles_assigner (assigned_by),
  CONSTRAINT fk_auth_user_roles_user FOREIGN KEY (user_id) REFERENCES auth_users (user_id),
  CONSTRAINT fk_auth_user_roles_role FOREIGN KEY (role_id) REFERENCES auth_roles (role_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS auth_role_permissions (
  role_id BIGINT UNSIGNED NOT NULL,
  permission_id BIGINT UNSIGNED NOT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (role_id, permission_id),
  KEY idx_auth_role_permissions_permission (permission_id),
  CONSTRAINT fk_auth_role_permissions_role FOREIGN KEY (role_id) REFERENCES auth_roles (role_id),
  CONSTRAINT fk_auth_role_permissions_permission FOREIGN KEY (permission_id) REFERENCES auth_permissions (permission_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS auth_login_logs (
  log_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NULL,
  username VARCHAR(64) NOT NULL,
  login_status ENUM('success','failed','disabled','locked') NOT NULL,
  ip_address VARCHAR(64) NULL,
  user_agent TEXT NULL,
  message VARCHAR(255) NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (log_id),
  KEY idx_auth_login_logs_user (user_id),
  KEY idx_auth_login_logs_username (username),
  KEY idx_auth_login_logs_status (login_status),
  KEY idx_auth_login_logs_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS auth_operation_logs (
  log_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NULL,
  username VARCHAR(64) NULL,
  action VARCHAR(128) NOT NULL,
  module_code VARCHAR(64) NULL,
  target_type VARCHAR(128) NULL,
  target_id VARCHAR(128) NULL,
  detail TEXT NULL,
  ip_address VARCHAR(64) NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (log_id),
  KEY idx_auth_operation_logs_user (user_id),
  KEY idx_auth_operation_logs_username (username),
  KEY idx_auth_operation_logs_action (action),
  KEY idx_auth_operation_logs_module (module_code),
  KEY idx_auth_operation_logs_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS auth_user_sessions (
  session_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  token_jti VARCHAR(128) NOT NULL,
  ip_address VARCHAR(64) NULL,
  user_agent TEXT NULL,
  expires_at DATETIME NOT NULL,
  revoked_at DATETIME NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (session_id),
  UNIQUE KEY uk_auth_user_sessions_jti (token_jti),
  KEY idx_auth_user_sessions_user (user_id),
  KEY idx_auth_user_sessions_expires (expires_at),
  KEY idx_auth_user_sessions_revoked (revoked_at),
  CONSTRAINT fk_auth_user_sessions_user FOREIGN KEY (user_id) REFERENCES auth_users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

INSERT INTO auth_roles (role_code, role_name, role_level, description, status) VALUES
('super_admin','超级管理员',1,'拥有全部系统权限','active'),
('admin','管理员',10,'管理老师、学生和访客账号','active'),
('teacher','老师/研究人员',30,'研究与教学用户','active'),
('student','学生/项目成员',50,'项目成员与学生用户','active'),
('visitor','访客',90,'公开访问与个人资料权限','active')
ON DUPLICATE KEY UPDATE role_name=VALUES(role_name), role_level=VALUES(role_level), description=VALUES(description);

INSERT INTO auth_permissions (permission_code,permission_name,module_code,module_name) VALUES
('home:view','访问首页','home','首页'),
('enhancer:search','增强子检索','enhancer','增强子检索'),
('enhancer:detail','增强子详情','enhancer','增强子检索'),
('gene:search','基因/转录本检索','gene','基因与转录本'),
('annotation:view','多组学注释查看','annotation','多组学注释'),
('network:view','网络可视化查看','network','网络可视化'),
('network:export','网络图导出','network','网络可视化'),
('download:public','公开数据下载','download','下载中心'),
('download:all','全部数据下载','download','下载中心'),
('help:view','帮助页面访问','help','帮助中心'),
('profile:view','查看个人资料','profile','个人中心'),
('profile:edit','编辑个人资料','profile','个人中心'),
('profile:password','修改个人密码','profile','个人中心'),
('user:view','查看用户列表','user','账号管理'),
('user:create','新增用户','user','账号管理'),
('user:update','编辑用户','user','账号管理'),
('user:disable','启用/禁用用户','user','账号管理'),
('user:delete','删除用户','user','账号管理'),
('user:reset_password','重置用户密码','user','账号管理'),
('log:view','查看日志','log','日志管理'),
('system:settings','系统设置','system','系统管理')
ON DUPLICATE KEY UPDATE permission_name=VALUES(permission_name), module_code=VALUES(module_code), module_name=VALUES(module_name);

-- 超级管理员：全部权限
INSERT IGNORE INTO auth_role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM auth_roles r CROSS JOIN auth_permissions p
WHERE r.role_code='super_admin';

-- 管理员：除删除超级管理员与系统设置外的管理权限由后端对象级规则进一步限制
INSERT IGNORE INTO auth_role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM auth_roles r CROSS JOIN auth_permissions p
WHERE r.role_code='admin' AND p.permission_code NOT IN ('user:delete','system:settings');

INSERT IGNORE INTO auth_role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM auth_roles r CROSS JOIN auth_permissions p
WHERE r.role_code='teacher' AND p.permission_code IN (
 'home:view','enhancer:search','enhancer:detail','gene:search','annotation:view','network:view','network:export',
 'download:public','download:all','help:view','profile:view','profile:edit','profile:password'
);

INSERT IGNORE INTO auth_role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM auth_roles r CROSS JOIN auth_permissions p
WHERE r.role_code='student' AND p.permission_code IN (
 'home:view','enhancer:search','enhancer:detail','gene:search','annotation:view','network:view','download:public',
 'help:view','profile:view','profile:edit','profile:password'
);

INSERT IGNORE INTO auth_role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM auth_roles r CROSS JOIN auth_permissions p
WHERE r.role_code='visitor' AND p.permission_code IN (
 'home:view','enhancer:search','enhancer:detail','gene:search','help:view','profile:view','profile:edit','profile:password'
);
