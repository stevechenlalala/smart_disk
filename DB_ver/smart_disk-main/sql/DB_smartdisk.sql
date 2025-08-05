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
