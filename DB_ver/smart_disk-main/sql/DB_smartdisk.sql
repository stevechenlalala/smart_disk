-- ------------------------------------------------------------
-- SmartDisk 初始化脚本（一次性建表）
-- 依赖：MySQL 5.7+（JSON 类型）
-- 字符集：统一 utf8mb4
-- ------------------------------------------------------------

-- 可选：创建库
CREATE DATABASE IF NOT EXISTS `db_smartdisk`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_general_ci;

USE `db_smartdisk`;

-- ------------------------------------------------------------
-- 顺序：先删子表再删父表
-- ------------------------------------------------------------
DROP TABLE IF EXISTS `sh_reco_exposure`;
DROP TABLE IF EXISTS `sh_event_log`;
DROP TABLE IF EXISTS `sh_like`;
DROP TABLE IF EXISTS `sh_favorite`;
DROP TABLE IF EXISTS `sh_resource`;
DROP TABLE IF EXISTS `sh_admin`;
DROP TABLE IF EXISTS `sh_user`;

-- ------------------------------------------------------------
-- 用户表
-- ------------------------------------------------------------
CREATE TABLE `sh_user` (
  `id`              BIGINT NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `account_number`  VARCHAR(16)  NOT NULL COMMENT '账号（手机号/邮箱）',
  `password`        VARCHAR(64)  NOT NULL COMMENT '密码（加密后）',
  `nickname`        VARCHAR(32)  NOT NULL COMMENT '用户昵称（如教师名）',
  `sign_in_time`    DATETIME     NOT NULL COMMENT '注册时间',
  `user_status`     TINYINT      NOT NULL DEFAULT 0 COMMENT '用户状态（0正常，1禁用）',
  `role`            ENUM('teacher') NOT NULL DEFAULT 'teacher' COMMENT '用户角色',
  `baidu_id`        VARCHAR(64)  DEFAULT NULL COMMENT '百度账号 ID（用于绑定）',
  -- 用户画像
  `subjects`        JSON         NULL COMMENT '学科偏好，如 ["数学","物理"]',
  `grade`           VARCHAR(16)  NULL COMMENT '年级/学段',
  `goal`            VARCHAR(64)  NULL COMMENT '目标（中考/高考/竞赛/备课等）',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `uk_user_account` (`account_number`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
  ROW_FORMAT=DYNAMIC
  COMMENT='用户表';

-- ------------------------------------------------------------
-- 管理员表
-- ------------------------------------------------------------
CREATE TABLE `sh_admin` (
  `id`              BIGINT NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `account_number`  VARCHAR(16)  NOT NULL COMMENT '管理员账号',
  `password`        VARCHAR(64)  NOT NULL COMMENT '密码（加密后）',
  `name`            VARCHAR(32)  NOT NULL COMMENT '管理员名称',
  `created_at`      DATETIME     NOT NULL COMMENT '创建时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `uk_admin_account` (`account_number`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
  ROW_FORMAT=DYNAMIC
  COMMENT='管理员表';

-- ------------------------------------------------------------
-- 资源表
-- ------------------------------------------------------------
CREATE TABLE `sh_resource` (
  `id`               BIGINT       NOT NULL AUTO_INCREMENT,
  `title`            VARCHAR(255) NOT NULL,
  `author`           VARCHAR(100) DEFAULT NULL,
  `description`      TEXT         DEFAULT NULL,
  `full_description` TEXT         DEFAULT NULL,
  `file_url`         VARCHAR(512) DEFAULT NULL COMMENT '资源链接或上传路径',
  `cover_url`        VARCHAR(512) DEFAULT NULL COMMENT '封面图地址',
  `publisher`        VARCHAR(100) DEFAULT NULL COMMENT '发布人账号',
  `click_count`      INT          NOT NULL DEFAULT 0,
  `like_count`       INT          NOT NULL DEFAULT 0,
  `favorite_count`   INT          NOT NULL DEFAULT 0,
  `created_at`       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  -- 资源画像
  `subject`          VARCHAR(32)  DEFAULT NULL,
  `grade`            VARCHAR(16)  DEFAULT NULL,
  `tags`             JSON         DEFAULT NULL,
  `difficulty`       TINYINT      DEFAULT NULL,
  `embedding_id`     BIGINT       DEFAULT NULL COMMENT '向量库ID（FAISS/Milvus）',
  PRIMARY KEY (`id`) USING BTREE,
  KEY `idx_subject` (`subject`),
  KEY `idx_grade` (`grade`),
  KEY `idx_res_subject_grade` (`subject`,`grade`,`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
  ROW_FORMAT=DYNAMIC
  COMMENT='资源表';

-- ------------------------------------------------------------
-- 收藏表
-- ------------------------------------------------------------
CREATE TABLE `sh_favorite` (
  `id`              BIGINT       NOT NULL AUTO_INCREMENT,
  `account_number`  VARCHAR(16)  NOT NULL,
  `resource_id`     BIGINT       NOT NULL,
  `created_at`      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `uniq_user_res` (`account_number`,`resource_id`),
  KEY `idx_user` (`account_number`),
  KEY `idx_res`  (`resource_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
  ROW_FORMAT=DYNAMIC
  COMMENT='用户收藏';

-- ------------------------------------------------------------
-- 点赞表（记录当前点赞状态）
-- ------------------------------------------------------------
CREATE TABLE `sh_like` (
  `id`              BIGINT       NOT NULL AUTO_INCREMENT,
  `account_number`  VARCHAR(16)  NOT NULL,
  `resource_id`     BIGINT       NOT NULL,
  `is_liked`        TINYINT      NOT NULL DEFAULT 1 COMMENT '1=已赞，0=取消',
  `updated_at`      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `uniq_user_res` (`account_number`,`resource_id`),
  KEY `idx_user` (`account_number`),
  KEY `idx_res`  (`resource_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
  ROW_FORMAT=DYNAMIC
  COMMENT='点赞关系';

-- ------------------------------------------------------------
-- 行为日志表（点击/点赞/取消赞/收藏/取消收藏）
-- ------------------------------------------------------------
CREATE TABLE `sh_event_log` (
  `id`              BIGINT       NOT NULL AUTO_INCREMENT,
  `account_number`  VARCHAR(16)  NOT NULL,
  `resource_id`     BIGINT       NOT NULL,
  `event_type`      ENUM('click','like','unlike','favorite','unfavorite','expose') NOT NULL,
  `event_value`     TINYINT      NOT NULL DEFAULT 1 COMMENT 'like=+1, unlike=-1, favorite=+1, unfavorite=-1, click=+1, expose=0',
  `created_at`      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`) USING BTREE,
  KEY `idx_user` (`account_number`),
  KEY `idx_res` (`resource_id`),
  KEY `idx_event` (`event_type`,`created_at`),
  KEY `idx_user_time` (`account_number`,`created_at`),
  KEY `idx_user_res` (`account_number`,`resource_id`),
  KEY `idx_event_time` (`event_type`,`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
  ROW_FORMAT=DYNAMIC
  COMMENT='统一埋点日志';

-- ------------------------------------------------------------
-- 推荐曝光表（用于记录推荐位曝光/排序）
-- ------------------------------------------------------------
CREATE TABLE `sh_reco_exposure` (
  `id`              BIGINT       NOT NULL AUTO_INCREMENT,
  `account_number`  VARCHAR(16)  NOT NULL,
  `resource_id`     BIGINT       NOT NULL,
  `scene`           VARCHAR(32)  NOT NULL COMMENT 'home/for_you 等',
  `position`        INT          NOT NULL COMMENT '曝光时的排名位次',
  `created_at`      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`) USING BTREE,
  KEY `idx_reco_user_time` (`account_number`,`created_at`),
  KEY `idx_reco_scene_time` (`scene`,`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
  ROW_FORMAT=DYNAMIC
  COMMENT='推荐曝光记录';


