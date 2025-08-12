USE db_smartdisk;

#DROP TABLE IF EXISTS `sh_user`;

CREATE TABLE `sh_user` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `account_number` VARCHAR(16) CHARACTER SET utf8mb3 COLLATE utf8_general_ci NOT NULL COMMENT '账号（手机号/邮箱）',
  `password` VARCHAR(64) CHARACTER SET utf8mb3 COLLATE utf8_general_ci NOT NULL COMMENT '密码（加密后）',
  `nickname` VARCHAR(32) CHARACTER SET utf8mb3 COLLATE utf8_general_ci NOT NULL COMMENT '用户昵称（如教师名）',
  `sign_in_time` DATETIME NOT NULL COMMENT '注册时间',
  `user_status` TINYINT DEFAULT 0 COMMENT '用户状态（0正常，1禁用）',
  `role` ENUM('teacher') NOT NULL DEFAULT 'teacher' COMMENT '用户角色',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `account_number` (`account_number`) USING BTREE
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb3 ROW_FORMAT=COMPACT;

ALTER TABLE sh_user
ADD COLUMN baidu_id VARCHAR(64) DEFAULT NULL COMMENT '百度账号 ID（用于绑定）';

#DROP TABLE IF EXISTS `sh_admin`;

CREATE TABLE `sh_admin` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `account_number` VARCHAR(16) CHARACTER SET utf8mb3 COLLATE utf8_general_ci NOT NULL COMMENT '管理员账号',
  `password` VARCHAR(64) CHARACTER SET utf8mb3 COLLATE utf8_general_ci NOT NULL COMMENT '密码（加密后）',
  `name` VARCHAR(32) CHARACTER SET utf8mb3 COLLATE utf8_general_ci NOT NULL COMMENT '管理员名称',
  `created_at` DATETIME NOT NULL COMMENT '创建时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `account_number` (`account_number`) USING BTREE
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb3 ROW_FORMAT=COMPACT;

CREATE TABLE sh_resource (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    author VARCHAR(100),
    description TEXT,
    full_description TEXT,
    file_url VARCHAR(512),       -- 可为资源链接，也可为上传路径
    cover_url VARCHAR(512),      -- 封面图地址
    publisher VARCHAR(100),      -- 发布人账号
    click_count INT DEFAULT 0,
    like_count INT DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 1) 资源表加收藏计数
ALTER TABLE sh_resource
  ADD COLUMN favorite_count INT NOT NULL DEFAULT 0 AFTER like_count;

-- 2) 用户收藏表（用于快速判断是否收藏 & 列表）
CREATE TABLE sh_favorite (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  account_number VARCHAR(16) NOT NULL,
  resource_id BIGINT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uniq_user_res (account_number, resource_id),
  KEY idx_user (account_number),
  KEY idx_res  (resource_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- 3) 点赞关系表（如果你要做“已点赞/取消点赞”的状态判断，建议单独存）
CREATE TABLE sh_like (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  account_number VARCHAR(16) NOT NULL,
  resource_id BIGINT NOT NULL,
  is_liked TINYINT NOT NULL DEFAULT 1,           -- 1=已赞，0=取消
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uniq_user_res (account_number, resource_id),
  KEY idx_user (account_number),
  KEY idx_res  (resource_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- 4) 行为日志表（统一埋点：点击/点赞/收藏… 做推荐用）
CREATE TABLE sh_event_log (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  account_number VARCHAR(16) NOT NULL,
  resource_id BIGINT NOT NULL,
  event_type ENUM('click','like','unlike','favorite','unfavorite') NOT NULL,
  event_value TINYINT NOT NULL DEFAULT 1,         -- like=+1, unlike=-1, favorite=+1, unfavorite=-1, click=+1
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_user (account_number),
  KEY idx_res  (resource_id),
  KEY idx_event (event_type, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

ALTER TABLE sh_favorite
  ADD UNIQUE KEY uniq_res (account_number, resource_id);

ALTER TABLE sh_like
  ADD UNIQUE KEY uniq_res (account_number, resource_id);
  
  USE db_smartdisk;

-- 用户画像（新增学科偏好）
ALTER TABLE sh_user
  ADD COLUMN subjects JSON NULL,      -- 例如 ["数学","物理"]
  ADD COLUMN grade VARCHAR(16) NULL,  -- 年级/阶段
  ADD COLUMN goal  VARCHAR(64) NULL;  -- 目标（中考/高考/竞赛等）

-- 资源画像（补标签/学科/难度/嵌入向量id）
ALTER TABLE sh_resource
  ADD COLUMN subject VARCHAR(32) NULL,
  ADD COLUMN grade   VARCHAR(16) NULL,
  ADD COLUMN tags    JSON NULL,
  ADD COLUMN difficulty TINYINT NULL,
  ADD COLUMN embedding_id BIGINT NULL;  -- 指向向量库id（FAISS/Milvus）
  
  CREATE INDEX idx_res_subject_grade ON sh_resource(subject, grade, created_at);

CREATE TABLE sh_reco_exposure (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  account_number VARCHAR(16) NOT NULL,
  resource_id BIGINT NOT NULL,
  scene VARCHAR(32) NOT NULL,   -- 'home'/'for_you' 等
  position INT NOT NULL,        -- 排名位次
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE sh_event_log
  ADD KEY idx_user_time (account_number, created_at),
  ADD KEY idx_user_res (account_number, resource_id),
  ADD KEY idx_event_time (event_type, created_at);

ALTER TABLE sh_resource
  ADD KEY idx_subject (subject),
  ADD KEY idx_grade (grade);



