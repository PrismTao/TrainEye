/*
 Navicat Premium Data Transfer

 Source Server         : 192.168.43.253-postgres
 Source Server Type    : PostgreSQL
 Source Server Version : 150018 (150018)
 Source Host           : 192.168.43.253:5432
 Source Catalog        : yolov8_platform
 Source Schema         : public

 Target Server Type    : PostgreSQL
 Target Server Version : 150018 (150018)
 File Encoding         : 65001

 Date: 06/08/2026 15:54:09
*/


-- ----------------------------
-- Sequence structure for audit_logs_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."audit_logs_id_seq";
CREATE SEQUENCE "public"."audit_logs_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;
ALTER SEQUENCE "public"."audit_logs_id_seq" OWNER TO "postgres";

-- ----------------------------
-- Sequence structure for revoked_tokens_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."revoked_tokens_id_seq";
CREATE SEQUENCE "public"."revoked_tokens_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;
ALTER SEQUENCE "public"."revoked_tokens_id_seq" OWNER TO "postgres";

-- ----------------------------
-- Sequence structure for role_permissions_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."role_permissions_id_seq";
CREATE SEQUENCE "public"."role_permissions_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;
ALTER SEQUENCE "public"."role_permissions_id_seq" OWNER TO "postgres";

-- ----------------------------
-- Sequence structure for users_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."users_id_seq";
CREATE SEQUENCE "public"."users_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;
ALTER SEQUENCE "public"."users_id_seq" OWNER TO "postgres";

-- ----------------------------
-- Table structure for annotation_projects
-- ----------------------------
DROP TABLE IF EXISTS "public"."annotation_projects";
CREATE TABLE "public"."annotation_projects" (
  "id" uuid NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" text COLLATE "pg_catalog"."default",
  "dataset_id" uuid,
  "classes" json NOT NULL,
  "class_keypoints" json,
  "image_directory" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "project_type" varchar COLLATE "pg_catalog"."default",
  "import_original_annotations" bool,
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "status" varchar COLLATE "pg_catalog"."default",
  "owner_id" int4
)
;
ALTER TABLE "public"."annotation_projects" OWNER TO "postgres";

-- ----------------------------
-- Table structure for audit_logs
-- ----------------------------
DROP TABLE IF EXISTS "public"."audit_logs";
CREATE TABLE "public"."audit_logs" (
  "id" int4 NOT NULL DEFAULT nextval('audit_logs_id_seq'::regclass),
  "user_id" int4,
  "username" varchar(50) COLLATE "pg_catalog"."default",
  "method" varchar(10) COLLATE "pg_catalog"."default" NOT NULL,
  "path" varchar(255) COLLATE "pg_catalog"."default" NOT NULL,
  "resource_type" varchar(50) COLLATE "pg_catalog"."default",
  "resource_id" varchar(100) COLLATE "pg_catalog"."default",
  "ip_address" varchar(45) COLLATE "pg_catalog"."default",
  "status_code" int4,
  "timestamp" timestamp(6)
)
;
ALTER TABLE "public"."audit_logs" OWNER TO "postgres";

-- ----------------------------
-- Table structure for datasets
-- ----------------------------
DROP TABLE IF EXISTS "public"."datasets";
CREATE TABLE "public"."datasets" (
  "id" uuid NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" text COLLATE "pg_catalog"."default",
  "path" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "classes" json NOT NULL,
  "image_count" int4,
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "status" varchar COLLATE "pg_catalog"."default",
  "is_external" bool,
  "task" varchar COLLATE "pg_catalog"."default",
  "train_count" int4,
  "val_count" int4,
  "test_count" int4,
  "owner_id" int4
)
;
ALTER TABLE "public"."datasets" OWNER TO "postgres";

-- ----------------------------
-- Table structure for detection_tasks
-- ----------------------------
DROP TABLE IF EXISTS "public"."detection_tasks";
CREATE TABLE "public"."detection_tasks" (
  "id" uuid NOT NULL,
  "model_id" uuid NOT NULL,
  "input_path" varchar COLLATE "pg_catalog"."default",
  "output_path" varchar COLLATE "pg_catalog"."default",
  "parameters" json NOT NULL,
  "status" varchar COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "owner_id" int4
)
;
ALTER TABLE "public"."detection_tasks" OWNER TO "postgres";

-- ----------------------------
-- Table structure for image_annotations
-- ----------------------------
DROP TABLE IF EXISTS "public"."image_annotations";
CREATE TABLE "public"."image_annotations" (
  "id" uuid NOT NULL,
  "project_id" uuid NOT NULL,
  "image_path" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "image_name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "annotations" json,
  "is_completed" bool,
  "created_at" timestamp(6),
  "updated_at" timestamp(6)
)
;
ALTER TABLE "public"."image_annotations" OWNER TO "postgres";

-- ----------------------------
-- Table structure for models
-- ----------------------------
DROP TABLE IF EXISTS "public"."models";
CREATE TABLE "public"."models" (
  "id" uuid NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" text COLLATE "pg_catalog"."default",
  "path" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "type" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "task" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "source" varchar COLLATE "pg_catalog"."default",
  "owner_id" int4
)
;
ALTER TABLE "public"."models" OWNER TO "postgres";

-- ----------------------------
-- Table structure for revoked_tokens
-- ----------------------------
DROP TABLE IF EXISTS "public"."revoked_tokens";
CREATE TABLE "public"."revoked_tokens" (
  "id" int4 NOT NULL DEFAULT nextval('revoked_tokens_id_seq'::regclass),
  "jti" varchar(255) COLLATE "pg_catalog"."default" NOT NULL,
  "username" varchar(50) COLLATE "pg_catalog"."default",
  "expires_at" timestamp(6),
  "created_at" timestamp(6)
)
;
ALTER TABLE "public"."revoked_tokens" OWNER TO "postgres";

-- ----------------------------
-- Records of revoked_tokens
-- ----------------------------
BEGIN;
COMMIT;

-- ----------------------------
-- Table structure for role_permissions
-- ----------------------------
DROP TABLE IF EXISTS "public"."role_permissions";
CREATE TABLE "public"."role_permissions" (
  "id" int4 NOT NULL DEFAULT nextval('role_permissions_id_seq'::regclass),
  "role" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "resource" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "action" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "created_at" timestamp(6)
)
;
ALTER TABLE "public"."role_permissions" OWNER TO "postgres";

-- ----------------------------
-- Records of role_permissions
-- ----------------------------
BEGIN;
COMMIT;

-- ----------------------------
-- Table structure for training_tasks
-- ----------------------------
DROP TABLE IF EXISTS "public"."training_tasks";
CREATE TABLE "public"."training_tasks" (
  "id" uuid NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "dataset_id" uuid,
  "model_id" uuid,
  "output_model_id" uuid,
  "parameters" json NOT NULL,
  "hardware_config" json,
  "status" varchar COLLATE "pg_catalog"."default",
  "start_time" timestamp(6),
  "end_time" timestamp(6),
  "log_path" varchar COLLATE "pg_catalog"."default",
  "tensorboard_path" varchar COLLATE "pg_catalog"."default",
  "process_id" varchar COLLATE "pg_catalog"."default",
  "last_checkpoint" varchar COLLATE "pg_catalog"."default",
  "owner_id" int4
)
;
ALTER TABLE "public"."training_tasks" OWNER TO "postgres";


-- ----------------------------
-- Table structure for users
-- ----------------------------
DROP TABLE IF EXISTS "public"."users";
CREATE TABLE "public"."users" (
  "id" int4 NOT NULL DEFAULT nextval('users_id_seq'::regclass),
  "username" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "password" varchar(255) COLLATE "pg_catalog"."default" NOT NULL,
  "role" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "is_active" bool,
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "last_login" timestamp(6),
  "is_password_changed" bool DEFAULT false
)
;
ALTER TABLE "public"."users" OWNER TO "postgres";

-- ----------------------------
-- Records of users
-- ----------------------------
BEGIN;
INSERT INTO "public"."users" ("id", "username", "password", "role", "is_active", "created_at", "updated_at", "last_login", "is_password_changed") VALUES (2, 'operator', '$pbkdf2-sha256$29000$1ZpzTundey9ljHGOEWLM2Q$.1CjknPxAWIpK/zap/TigqtXW.7oYrTsHgQvHouD0nU', 'operator', 't', '2026-08-04 08:01:17.287009', '2026-08-04 08:01:17.287021', NULL, 'f');
INSERT INTO "public"."users" ("id", "username", "password", "role", "is_active", "created_at", "updated_at", "last_login", "is_password_changed") VALUES (1, 'admin', '$pbkdf2-sha256$29000$mZNSSolRKkUIAeDcW0tJ6Q$xP/CnZVB6j.7g6VlCu25wP3cXvz1hxeLVHgjimQtqhQ', 'admin', 't', '2026-08-03 12:24:24.216222', '2026-08-06 07:20:55.471366', '2026-08-06 07:20:55.46782', 'f');
COMMIT;

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."audit_logs_id_seq"
OWNED BY "public"."audit_logs"."id";
SELECT setval('"public"."audit_logs_id_seq"', 33, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."revoked_tokens_id_seq"
OWNED BY "public"."revoked_tokens"."id";
SELECT setval('"public"."revoked_tokens_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."role_permissions_id_seq"
OWNED BY "public"."role_permissions"."id";
SELECT setval('"public"."role_permissions_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."users_id_seq"
OWNED BY "public"."users"."id";
SELECT setval('"public"."users_id_seq"', 2, true);

-- ----------------------------
-- Indexes structure for table annotation_projects
-- ----------------------------
CREATE INDEX "ix_annotation_projects_name" ON "public"."annotation_projects" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table annotation_projects
-- ----------------------------
ALTER TABLE "public"."annotation_projects" ADD CONSTRAINT "annotation_projects_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table audit_logs
-- ----------------------------
CREATE INDEX "ix_audit_logs_id" ON "public"."audit_logs" USING btree (
  "id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table audit_logs
-- ----------------------------
ALTER TABLE "public"."audit_logs" ADD CONSTRAINT "audit_logs_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table datasets
-- ----------------------------
CREATE INDEX "ix_datasets_name" ON "public"."datasets" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table datasets
-- ----------------------------
ALTER TABLE "public"."datasets" ADD CONSTRAINT "datasets_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table detection_tasks
-- ----------------------------
ALTER TABLE "public"."detection_tasks" ADD CONSTRAINT "detection_tasks_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table image_annotations
-- ----------------------------
ALTER TABLE "public"."image_annotations" ADD CONSTRAINT "image_annotations_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table models
-- ----------------------------
CREATE INDEX "ix_models_name" ON "public"."models" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table models
-- ----------------------------
ALTER TABLE "public"."models" ADD CONSTRAINT "models_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table revoked_tokens
-- ----------------------------
CREATE INDEX "ix_revoked_tokens_id" ON "public"."revoked_tokens" USING btree (
  "id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE UNIQUE INDEX "ix_revoked_tokens_jti" ON "public"."revoked_tokens" USING btree (
  "jti" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table revoked_tokens
-- ----------------------------
ALTER TABLE "public"."revoked_tokens" ADD CONSTRAINT "revoked_tokens_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table role_permissions
-- ----------------------------
CREATE INDEX "ix_role_permissions_id" ON "public"."role_permissions" USING btree (
  "id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "ix_role_permissions_role" ON "public"."role_permissions" USING btree (
  "role" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table role_permissions
-- ----------------------------
ALTER TABLE "public"."role_permissions" ADD CONSTRAINT "role_permissions_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table training_tasks
-- ----------------------------
CREATE INDEX "ix_training_tasks_name" ON "public"."training_tasks" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table training_tasks
-- ----------------------------
ALTER TABLE "public"."training_tasks" ADD CONSTRAINT "training_tasks_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table users
-- ----------------------------
CREATE INDEX "ix_users_id" ON "public"."users" USING btree (
  "id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE UNIQUE INDEX "ix_users_username" ON "public"."users" USING btree (
  "username" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table users
-- ----------------------------
ALTER TABLE "public"."users" ADD CONSTRAINT "users_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Foreign Keys structure for table annotation_projects
-- ----------------------------
ALTER TABLE "public"."annotation_projects" ADD CONSTRAINT "annotation_projects_dataset_id_fkey" FOREIGN KEY ("dataset_id") REFERENCES "public"."datasets" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;
ALTER TABLE "public"."annotation_projects" ADD CONSTRAINT "annotation_projects_owner_id_fkey" FOREIGN KEY ("owner_id") REFERENCES "public"."users" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;

-- ----------------------------
-- Foreign Keys structure for table datasets
-- ----------------------------
ALTER TABLE "public"."datasets" ADD CONSTRAINT "datasets_owner_id_fkey" FOREIGN KEY ("owner_id") REFERENCES "public"."users" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;

-- ----------------------------
-- Foreign Keys structure for table detection_tasks
-- ----------------------------
ALTER TABLE "public"."detection_tasks" ADD CONSTRAINT "detection_tasks_model_id_fkey" FOREIGN KEY ("model_id") REFERENCES "public"."models" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;
ALTER TABLE "public"."detection_tasks" ADD CONSTRAINT "detection_tasks_owner_id_fkey" FOREIGN KEY ("owner_id") REFERENCES "public"."users" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;

-- ----------------------------
-- Foreign Keys structure for table image_annotations
-- ----------------------------
ALTER TABLE "public"."image_annotations" ADD CONSTRAINT "image_annotations_project_id_fkey" FOREIGN KEY ("project_id") REFERENCES "public"."annotation_projects" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;

-- ----------------------------
-- Foreign Keys structure for table models
-- ----------------------------
ALTER TABLE "public"."models" ADD CONSTRAINT "models_owner_id_fkey" FOREIGN KEY ("owner_id") REFERENCES "public"."users" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;

-- ----------------------------
-- Foreign Keys structure for table training_tasks
-- ----------------------------
ALTER TABLE "public"."training_tasks" ADD CONSTRAINT "training_tasks_dataset_id_fkey" FOREIGN KEY ("dataset_id") REFERENCES "public"."datasets" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;
ALTER TABLE "public"."training_tasks" ADD CONSTRAINT "training_tasks_model_id_fkey" FOREIGN KEY ("model_id") REFERENCES "public"."models" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;
ALTER TABLE "public"."training_tasks" ADD CONSTRAINT "training_tasks_output_model_id_fkey" FOREIGN KEY ("output_model_id") REFERENCES "public"."models" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;
ALTER TABLE "public"."training_tasks" ADD CONSTRAINT "training_tasks_owner_id_fkey" FOREIGN KEY ("owner_id") REFERENCES "public"."users" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION;
