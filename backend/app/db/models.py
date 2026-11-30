"""科研业务表说明。

现有业务表由 MySQL 脚本预先创建，数据维护模块按
``app.services.data_import_specs`` 白名单进行 SQLAlchemy 反射，避免 ORM 模型与真实
科研表结构漂移。账户和 data_* 维护表仍使用显式 ORM 模型。
"""
