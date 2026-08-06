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
-- Records of annotation_projects
-- ----------------------------
BEGIN;
INSERT INTO "public"."annotation_projects" ("id", "name", "description", "dataset_id", "classes", "class_keypoints", "image_directory", "project_type", "import_original_annotations", "created_at", "updated_at", "status", "owner_id") VALUES ('0da55ec5-5c4e-41f3-804e-7e798534a86e', 'test', '是的发烧', NULL, '["car", "person", "truck"]', 'null', '/Volumes/others/PycharmProjects/TrainEye/app/static/annotations/project_test_892d4565-a97f-4b08-adde-a6cf5564f7eb/images', 'detection', 't', '2026-08-04 07:38:16.836754', '2026-08-04 07:38:16.897185', 'active', 1);
INSERT INTO "public"."annotation_projects" ("id", "name", "description", "dataset_id", "classes", "class_keypoints", "image_directory", "project_type", "import_original_annotations", "created_at", "updated_at", "status", "owner_id") VALUES ('ae8ef72a-2b36-4e37-9a39-5531083f5497', '安措-安全围栏', '', NULL, '["head"]', 'null', '/Users/liutao/Desktop/【测试样本】/安措-安全围栏', 'pose', 'f', '2026-08-06 03:29:38.938247', '2026-08-06 03:29:38.938259', 'active', 1);
COMMIT;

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
-- Records of audit_logs
-- ----------------------------
BEGIN;
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (1, NULL, NULL, 'POST', '/api/auth/users/', 'auth', 'users', '127.0.0.1', 307, '2026-08-04 08:01:17.178583');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (2, NULL, NULL, 'POST', '/api/auth/users', 'auth', 'users', '127.0.0.1', 200, '2026-08-04 08:01:17.433489');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (3, NULL, NULL, 'POST', '/api/training/', 'training', '', '127.0.0.1', 200, '2026-08-04 08:02:28.066895');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (4, NULL, NULL, 'POST', '/api/training/213d8ddb-9d33-490c-8bb5-91f04eb26dfe/start', 'training', '213d8ddb-9d33-490c-8bb5-91f04eb26dfe', '127.0.0.1', 200, '2026-08-04 08:02:39.197704');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (5, NULL, NULL, 'DELETE', '/api/training/213d8ddb-9d33-490c-8bb5-91f04eb26dfe', 'training', '213d8ddb-9d33-490c-8bb5-91f04eb26dfe', '127.0.0.1', 200, '2026-08-04 08:33:32.680782');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (6, NULL, NULL, 'POST', '/api/training/', 'training', '', '127.0.0.1', 200, '2026-08-04 08:33:48.376597');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (7, NULL, NULL, 'POST', '/api/training/78593837-697c-4d85-9387-6d8989d0704c/start', 'training', '78593837-697c-4d85-9387-6d8989d0704c', '127.0.0.1', 200, '2026-08-04 08:33:54.416933');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (8, NULL, NULL, 'DELETE', '/api/training/78593837-697c-4d85-9387-6d8989d0704c', 'training', '78593837-697c-4d85-9387-6d8989d0704c', '127.0.0.1', 200, '2026-08-04 08:51:16.201898');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (9, NULL, NULL, 'POST', '/api/training/', 'training', '', '127.0.0.1', 200, '2026-08-04 08:51:34.632491');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (10, NULL, NULL, 'POST', '/api/training/2e792801-9690-408f-beed-88ed88195b4e/start', 'training', '2e792801-9690-408f-beed-88ed88195b4e', '127.0.0.1', 200, '2026-08-04 08:51:43.510284');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (11, NULL, NULL, 'DELETE', '/api/training/2e792801-9690-408f-beed-88ed88195b4e', 'training', '2e792801-9690-408f-beed-88ed88195b4e', '127.0.0.1', 200, '2026-08-04 09:14:34.778836');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (12, NULL, NULL, 'POST', '/api/training/', 'training', '', '127.0.0.1', 200, '2026-08-04 09:15:45.5707');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (13, NULL, NULL, 'POST', '/api/training/42ba4c4b-3115-496a-b76f-6a46a17292f9/start', 'training', '42ba4c4b-3115-496a-b76f-6a46a17292f9', '127.0.0.1', 200, '2026-08-04 09:15:51.431');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (14, NULL, NULL, 'DELETE', '/api/training/42ba4c4b-3115-496a-b76f-6a46a17292f9', 'training', '42ba4c4b-3115-496a-b76f-6a46a17292f9', '127.0.0.1', 200, '2026-08-04 09:29:37.351284');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (15, NULL, NULL, 'POST', '/api/training/', 'training', '', '127.0.0.1', 200, '2026-08-04 09:30:31.003635');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (16, NULL, NULL, 'POST', '/api/training/660f3582-1972-4e59-bbcd-109e9395597c/start', 'training', '660f3582-1972-4e59-bbcd-109e9395597c', '127.0.0.1', 200, '2026-08-04 09:30:35.213012');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (17, NULL, NULL, 'DELETE', '/api/training/660f3582-1972-4e59-bbcd-109e9395597c', 'training', '660f3582-1972-4e59-bbcd-109e9395597c', '127.0.0.1', 200, '2026-08-04 09:38:17.485523');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (18, NULL, NULL, 'POST', '/api/training/', 'training', '', '127.0.0.1', 200, '2026-08-04 09:38:50.898019');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (19, NULL, NULL, 'POST', '/api/training/be9d4449-ff56-47c7-99f3-5828dcdfb2fa/start', 'training', 'be9d4449-ff56-47c7-99f3-5828dcdfb2fa', '127.0.0.1', 200, '2026-08-04 09:39:19.600005');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (20, NULL, NULL, 'POST', '/api/training/be9d4449-ff56-47c7-99f3-5828dcdfb2fa/start', 'training', 'be9d4449-ff56-47c7-99f3-5828dcdfb2fa', '127.0.0.1', 200, '2026-08-04 09:39:19.70882');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (21, NULL, NULL, 'POST', '/api/training/be9d4449-ff56-47c7-99f3-5828dcdfb2fa/start', 'training', 'be9d4449-ff56-47c7-99f3-5828dcdfb2fa', '127.0.0.1', 200, '2026-08-04 09:39:19.811954');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (22, NULL, NULL, 'DELETE', '/api/training/be9d4449-ff56-47c7-99f3-5828dcdfb2fa', 'training', 'be9d4449-ff56-47c7-99f3-5828dcdfb2fa', '127.0.0.1', 200, '2026-08-04 09:40:20.804123');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (23, NULL, NULL, 'POST', '/api/training/', 'training', '', '127.0.0.1', 200, '2026-08-04 09:42:05.662389');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (24, NULL, NULL, 'POST', '/api/training/0d5f1439-e25d-4d80-b25e-1676492ef9fd/start', 'training', '0d5f1439-e25d-4d80-b25e-1676492ef9fd', '127.0.0.1', 200, '2026-08-04 09:42:11.035426');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (25, NULL, NULL, 'POST', '/api/training/0d5f1439-e25d-4d80-b25e-1676492ef9fd/resume', 'training', '0d5f1439-e25d-4d80-b25e-1676492ef9fd', '127.0.0.1', 200, '2026-08-04 09:46:25.488742');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (26, NULL, NULL, 'POST', '/api/training/0d5f1439-e25d-4d80-b25e-1676492ef9fd/stop', 'training', '0d5f1439-e25d-4d80-b25e-1676492ef9fd', '127.0.0.1', 200, '2026-08-04 09:48:13.078655');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (27, NULL, NULL, 'DELETE', '/api/training/0d5f1439-e25d-4d80-b25e-1676492ef9fd', 'training', '0d5f1439-e25d-4d80-b25e-1676492ef9fd', '127.0.0.1', 200, '2026-08-04 09:48:29.851604');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (28, NULL, NULL, 'POST', '/api/training/', 'training', '', '127.0.0.1', 200, '2026-08-04 09:49:25.924332');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (29, NULL, NULL, 'POST', '/api/training/20cb4450-16d5-40ee-8aaa-9dbe92b39464/start', 'training', '20cb4450-16d5-40ee-8aaa-9dbe92b39464', '127.0.0.1', 200, '2026-08-04 09:49:32.55203');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (30, NULL, NULL, 'POST', '/api/models/import-default', 'models', 'import-default', '127.0.0.1', 200, '2026-08-04 10:24:16.409789');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (31, NULL, NULL, 'POST', '/api/models/58a2628b-1d47-4190-8db3-9c0e673e95ba/analyze', 'models', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '127.0.0.1', 200, '2026-08-05 10:17:42.350774');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (32, NULL, NULL, 'POST', '/api/models/', 'models', '', '127.0.0.1', 200, '2026-08-06 02:39:10.125248');
INSERT INTO "public"."audit_logs" ("id", "user_id", "username", "method", "path", "resource_type", "resource_id", "ip_address", "status_code", "timestamp") VALUES (33, NULL, NULL, 'POST', '/api/training/', 'training', '', '127.0.0.1', 200, '2026-08-06 07:21:12.601413');
COMMIT;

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
-- Records of datasets
-- ----------------------------
BEGIN;
INSERT INTO "public"."datasets" ("id", "name", "description", "path", "classes", "image_count", "created_at", "updated_at", "status", "is_external", "task", "train_count", "val_count", "test_count", "owner_id") VALUES ('b52fc825-cf66-4c9d-8a5b-c35017d29ad2', '测试数据集', '', '/Volumes/others/PycharmProjects/TrainEye/app/static/datasets/39bbc9de-83f0-45e8-9936-4482696ccb9a', '["car", "person", "truck"]', 4, '2026-08-04 09:49:13.403597', '2026-08-04 09:49:13.403615', 'available', 'f', 'detect', 0, 0, 0, 1);
INSERT INTO "public"."datasets" ("id", "name", "description", "path", "classes", "image_count", "created_at", "updated_at", "status", "is_external", "task", "train_count", "val_count", "test_count", "owner_id") VALUES ('0c43fa5a-d8e0-4fdb-9a17-0b5a1bd23643', '123', '地方', '/Volumes/others/PycharmProjects/TrainEye/app/static/datasets/5c5b0f07-bd08-490c-97c4-cf1d22a1f6b1', '["car", "person", "truck"]', 2, '2026-08-06 03:06:55.119458', '2026-08-06 03:06:55.119467', 'available', 'f', 'detection', 0, 0, 0, 1);
COMMIT;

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
-- Records of detection_tasks
-- ----------------------------
BEGIN;
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('c75674fe-f40d-4216-bef9-c17ce3536822', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/5db4a5ea-a33c-4143-b113-edb0453e4998/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/5db4a5ea-a33c-4143-b113-edb0453e4998', '{"conf_thres": 0.1, "iou_thres": 0.1, "inference_time_ms": 106.1}', 'completed', '2026-08-04 09:24:15.263764', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('4d211ab3-0871-4ac6-b9b0-4644ac3bf117', '0a33e913-8a55-49b9-9760-43798f01f21c', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/19dbd468-3c0e-4265-a303-cdef513c4b56/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/19dbd468-3c0e-4265-a303-cdef513c4b56', '{"conf_thres": 0.1, "iou_thres": 0.45, "inference_time_ms": 107.6}', 'completed', '2026-08-04 09:24:32.914938', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('8759c5c5-389c-4d6d-acde-b8c0a9723354', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/4ad12af4-ee26-49db-9334-2dfcc7e576d9/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/4ad12af4-ee26-49db-9334-2dfcc7e576d9', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 110.2}', 'completed', '2026-08-04 09:21:10.468301', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('9d1c0372-d055-4ddb-8b32-8d5ba9298d54', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/27ef3931-899e-4c95-a05c-99d5d3bf5059/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/27ef3931-899e-4c95-a05c-99d5d3bf5059', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 139.8}', 'completed', '2026-08-04 09:21:53.58832', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('93d926d3-5f3e-45a0-a0ba-4680c9544942', '0a33e913-8a55-49b9-9760-43798f01f21c', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/093125d6-48ea-46ef-95a3-9fac5cbaa1a4/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/093125d6-48ea-46ef-95a3-9fac5cbaa1a4', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 126.4}', 'completed', '2026-08-04 09:21:54.15862', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('e81a77c2-41a5-488b-a2f1-d51283c9cd1c', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/89e3c959-a776-48fe-b50b-b9ff0b8c7cab/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/89e3c959-a776-48fe-b50b-b9ff0b8c7cab', '{"conf_thres": 0.5, "iou_thres": 0.45, "inference_time_ms": 477.9}', 'completed', '2026-08-04 09:22:49.202772', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('62887a28-0163-4aa5-a0a8-7628a95618b4', '0a33e913-8a55-49b9-9760-43798f01f21c', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/35041769-14cf-4829-85bb-16dcfbfc2d70/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/35041769-14cf-4829-85bb-16dcfbfc2d70', '{"conf_thres": 0.5, "iou_thres": 0.45, "inference_time_ms": 187.7}', 'completed', '2026-08-04 09:22:52.738276', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('6bcb02d5-3032-441d-9904-fe75e1d4bdc3', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/70800b2c-91dd-4f6c-8be4-de5bb2e1f1d4/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/70800b2c-91dd-4f6c-8be4-de5bb2e1f1d4', '{"conf_thres": 0.1, "iou_thres": 0.45, "inference_time_ms": 171.2}', 'completed', '2026-08-04 09:23:08.542771', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('04b96ed9-646a-48c4-9cb5-a0ab65660612', '0a33e913-8a55-49b9-9760-43798f01f21c', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/09784c48-6aea-4b4d-ba35-353774fa00de/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/09784c48-6aea-4b4d-ba35-353774fa00de', '{"conf_thres": 0.1, "iou_thres": 0.45, "inference_time_ms": 167.4}', 'completed', '2026-08-04 09:23:09.184466', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('20b590c0-e5f5-4fad-8f62-66e84e629f6a', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/d7d025d9-4a68-4ae8-8fba-01c6b0f144e5/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/d7d025d9-4a68-4ae8-8fba-01c6b0f144e5', '{"conf_thres": 0.1, "iou_thres": 0.15, "inference_time_ms": 103.0}', 'completed', '2026-08-04 09:24:59.312416', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('9fe80b40-67e5-4ef9-a0dd-f59e27929669', '0a33e913-8a55-49b9-9760-43798f01f21c', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/6a9aae2c-6906-4a11-8f44-5cabe7fe04b0/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/6a9aae2c-6906-4a11-8f44-5cabe7fe04b0', '{"conf_thres": 0.1, "iou_thres": 0.15, "inference_time_ms": 112.9}', 'completed', '2026-08-04 09:25:12.261936', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('3513414a-56a7-46a9-bcb3-d948a586dcdb', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/31710a8a-860e-4bbd-b468-fb6fff8cd690/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/31710a8a-860e-4bbd-b468-fb6fff8cd690', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 99.1}', 'completed', '2026-08-05 02:38:40.713913', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('9ad33bfa-701f-409e-b199-a02b81cd6d1f', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/bbcfc20e-29b7-4faf-ad3f-c3feaf28e26d/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/bbcfc20e-29b7-4faf-ad3f-c3feaf28e26d', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 88.5}', 'completed', '2026-08-05 02:40:27.031732', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ac43b3e9-efa1-433d-a1c1-7202fb4d36cc', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/f2afd6f9-7183-4445-85fc-7774710d933e/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/f2afd6f9-7183-4445-85fc-7774710d933e', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 105.8}', 'completed', '2026-08-05 02:28:35.54408', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('c5397f7b-55b8-48ca-9a8a-233d3171de3b', '30d0b16d-7672-4e7d-985c-ca936acbbb55', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/054a194e-e0b3-4618-9fea-e52336e6eef2/input_0.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/054a194e-e0b3-4618-9fea-e52336e6eef2', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 25661.3}', 'completed', '2026-08-06 06:05:03.984231', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('8297dcc8-0d27-406c-9fbc-d0c96bd6ee13', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/b4ef02af-232e-4893-aa02-576084c8f9fd/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/b4ef02af-232e-4893-aa02-576084c8f9fd', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 99.8}', 'completed', '2026-08-05 02:45:52.010024', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('0e1aab2e-3c28-4247-bbcb-98f1752397f3', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/fc459d96-61f0-4022-a3f6-477c2bdb4f35/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/fc459d96-61f0-4022-a3f6-477c2bdb4f35', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 124.3}', 'completed', '2026-08-05 02:43:49.645909', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('00fc4c4e-bd12-4b0c-acf7-f787d14e6d3d', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/834a0618-a37d-4d9b-b0ad-706c44cf2b42/input.mp4', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/834a0618-a37d-4d9b-b0ad-706c44cf2b42', '{"conf_thres": 0.25, "iou_thres": 0.45, "total_frames": 29456, "processed_frames": 982}', 'completed', '2026-08-05 02:48:38.233061', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('c37fec19-e4a2-4b34-8e54-314044630d83', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/e64ec60d-17cc-4553-8539-3d305df764e0/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/e64ec60d-17cc-4553-8539-3d305df764e0', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 135.4}', 'completed', '2026-08-05 03:02:24.167535', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('395a8143-5ea8-4f3e-80fa-00d26d8627b1', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/179d96c6-4391-4f38-9756-1b4d6153b5bb/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/179d96c6-4391-4f38-9756-1b4d6153b5bb', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 113.6}', 'completed', '2026-08-05 03:43:12.196076', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('35b9c558-2294-438f-be1c-5d2d69528940', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/20b4ef5b-eb6b-44e5-87fe-60280d920602/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/20b4ef5b-eb6b-44e5-87fe-60280d920602', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 190.0}', 'completed', '2026-08-05 07:41:42.322985', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ed6f90c4-3c7d-42b8-b5ea-1047beb276c0', '0a33e913-8a55-49b9-9760-43798f01f21c', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/2c70a2d3-6a01-4f51-b2b9-f2cf7a337dc4/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/2c70a2d3-6a01-4f51-b2b9-f2cf7a337dc4', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 119.5}', 'completed', '2026-08-05 03:43:25.012647', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('46c97da9-853b-424f-bf8e-b0c56a0d84cb', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/85dddedb-9002-48b4-b0e9-59aa0b3e669e/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/85dddedb-9002-48b4-b0e9-59aa0b3e669e', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 164.8}', 'completed', '2026-08-05 03:46:00.049148', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('bb32b8be-a8b9-4639-b60e-caa58875326f', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/711b878f-bbb5-4b6a-9a2a-0e8416e0740f/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/711b878f-bbb5-4b6a-9a2a-0e8416e0740f', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 147.9}', 'completed', '2026-08-05 03:46:32.907438', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('93cdf649-65c2-4641-9e41-d728300db8ad', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/d1bf9052-2329-4809-bdd0-be8bd45944f5/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/d1bf9052-2329-4809-bdd0-be8bd45944f5', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 89.3}', 'completed', '2026-08-05 03:47:29.140336', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('e42e345c-3de4-4daf-ac5a-53957bf7b70c', '0a33e913-8a55-49b9-9760-43798f01f21c', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/f8fcf814-3439-4d57-b7ed-cb6c1e6c0882/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/f8fcf814-3439-4d57-b7ed-cb6c1e6c0882', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 101.3}', 'completed', '2026-08-05 03:47:29.539912', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('e77de919-62a6-4c2f-b5d9-a432c2e349ba', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/6aa3817f-e655-469e-a7db-7d35e9f339d5/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/6aa3817f-e655-469e-a7db-7d35e9f339d5', '{"conf_thres": 0.25, "iou_thres": 0.45, "error": "AlgorithmRegistry.get() missing 1 required positional argument: ''name''"}', 'failed', '2026-08-05 06:28:19.414705', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('6122af35-df11-4649-9717-cbf7a7488e69', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/f72ec1b5-e089-4721-b986-8deb7bab348e/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/f72ec1b5-e089-4721-b986-8deb7bab348e', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 187.3}', 'completed', '2026-08-05 07:46:29.885938', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('41a8eaa5-5c7a-4a51-b061-de9d8c9e19b2', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/15fb1142-b1ba-40c7-98ac-95311e646a7a/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/15fb1142-b1ba-40c7-98ac-95311e646a7a', '{"conf_thres": 0.25, "iou_thres": 0.45, "error": "AlgorithmRegistry.get() missing 1 required positional argument: ''name''"}', 'failed', '2026-08-05 06:38:38.273732', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('39896648-5e6f-4e29-834c-d851b4410022', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/a179f8e4-bb9c-4fd4-ae95-f9f0328752a4/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/a179f8e4-bb9c-4fd4-ae95-f9f0328752a4', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 121.9}', 'completed', '2026-08-05 06:46:40.652472', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('d53d9670-18fb-4ee1-9a6b-ad67303d9ce0', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/8a700515-0d3f-4017-aa59-64b8c57e354a/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/8a700515-0d3f-4017-aa59-64b8c57e354a', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 357.8}', 'completed', '2026-08-05 08:32:25.831729', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('9eba0683-b975-47b1-8885-1aef0249b016', '30d0b16d-7672-4e7d-985c-ca936acbbb55', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/5265afd6-6a8f-4dd7-8807-8f4f32b9c844/input_0.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/5265afd6-6a8f-4dd7-8807-8f4f32b9c844', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 14115.2}', 'completed', '2026-08-06 06:10:57.444837', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('cc7a8b08-bed1-42c6-80f2-f9b375809e70', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/60b84cd1-da41-4c9f-9b40-6d26cf180e1b/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/60b84cd1-da41-4c9f-9b40-6d26cf180e1b', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 174.5}', 'completed', '2026-08-05 07:53:42.934199', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('52f54a68-722f-4129-8921-0c1234c2a57c', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/769a9f15-10b8-4c8e-b67a-dd7c0d84a866/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/769a9f15-10b8-4c8e-b67a-dd7c0d84a866', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 115.4}', 'completed', '2026-08-05 07:56:01.957715', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ed859456-451a-40b3-93ff-942fd20c2045', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/30dac8f2-d35d-4765-91eb-38da8563a784/input.jpeg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/30dac8f2-d35d-4765-91eb-38da8563a784', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 127.6}', 'completed', '2026-08-05 07:58:57.502495', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('583d8288-4434-44df-98d9-46f78aad93d6', '30d0b16d-7672-4e7d-985c-ca936acbbb55', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/baeac919-7c28-4403-8ec8-b95381aab533/input_0.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/baeac919-7c28-4403-8ec8-b95381aab533', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 25054.7}', 'completed', '2026-08-06 06:12:50.556645', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('497e740a-4fd1-4315-aa47-3d456b15b468', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/711fb888-412f-487d-83fc-44337a27d2d3/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/711fb888-412f-487d-83fc-44337a27d2d3', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 136.1}', 'completed', '2026-08-05 08:35:15.460478', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('53a46361-d6ee-4a3a-be67-c44849714912', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/932e1bfb-7dac-41c5-94ce-9dbf8c5a8b00/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/932e1bfb-7dac-41c5-94ce-9dbf8c5a8b00', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 132.7}', 'completed', '2026-08-05 08:35:16.302668', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('7b88ff65-3ae6-401b-ac19-270a0be1ea47', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/d6695804-6471-4ab1-86d9-6194aabbbcc3/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/d6695804-6471-4ab1-86d9-6194aabbbcc3', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 137.5}', 'completed', '2026-08-05 08:35:17.045087', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('b16d302c-6bb3-4bfa-9a1a-ec220a752bc5', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/a0178a4d-c05c-4bfc-86ac-87634c28d6bf/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/a0178a4d-c05c-4bfc-86ac-87634c28d6bf', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 129.5}', 'completed', '2026-08-05 08:35:18.728035', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('2506ac48-9a1d-45cc-90b8-5f091302cef9', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/e54fb230-1d17-4d3e-9905-8fd3d58eb5c1/input_0.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/e54fb230-1d17-4d3e-9905-8fd3d58eb5c1', '{"conf_thres": 0.3, "iou_thres": 0.45, "inference_time_ms": 2092.2}', 'completed', '2026-08-06 06:14:57.398659', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('049317ec-f494-47d5-a977-0a08a0656ea6', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/2efb198d-cd99-4054-9872-e8d1f31d4895/input_0.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/2efb198d-cd99-4054-9872-e8d1f31d4895', '{"conf_thres": 0.3, "iou_thres": 0.45, "inference_time_ms": 12388.3}', 'completed', '2026-08-06 06:22:37.364291', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('1769e2bb-3f49-4698-a169-66418618ea60', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/5832aa13-4aac-44f8-aa02-9bb7ea3fc2ef/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/5832aa13-4aac-44f8-aa02-9bb7ea3fc2ef', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 140.7}', 'completed', '2026-08-05 08:35:21.802407', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('178e052d-a107-4d84-8ca2-2c65abc3c4ff', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/a3fbae20-5f7d-4cfc-b3eb-9a2229ffae24/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/a3fbae20-5f7d-4cfc-b3eb-9a2229ffae24', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 141.6}', 'completed', '2026-08-05 08:34:42.250951', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('a3c4af9b-3f8c-4888-a155-8da0328bc8e2', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/b2b72e6f-52ef-443a-b520-a430448bb32a/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/b2b72e6f-52ef-443a-b520-a430448bb32a', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 149.9}', 'completed', '2026-08-05 08:34:19.515976', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('5aaed987-c2eb-40a9-9618-58cceb1b6442', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/94c046dc-cec5-4a6c-a468-3ca7edb24127/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/94c046dc-cec5-4a6c-a468-3ca7edb24127', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 161.5}', 'completed', '2026-08-05 08:34:41.433301', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('83508caa-73c5-4731-8980-b9459b91f869', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/2bd3b7dd-f231-4df7-bdd4-66e5390dd5af/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/2bd3b7dd-f231-4df7-bdd4-66e5390dd5af', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 134.8}', 'completed', '2026-08-05 08:34:43.307357', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('959b558b-6e0e-4c8e-b425-451e2a33b68d', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/918bacf5-85b2-442c-b12e-86f97c96c327/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/918bacf5-85b2-442c-b12e-86f97c96c327', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 137.1}', 'completed', '2026-08-05 08:34:44.351061', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('d937a1ab-e067-4b6d-b59a-17b55a4107ab', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/261238be-1947-4c85-af6b-307c8ffde092/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/261238be-1947-4c85-af6b-307c8ffde092', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 135.7}', 'completed', '2026-08-05 08:34:45.71117', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ddbb2de1-23f2-4e05-a7b6-4003d11d26c7', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/46b2822a-f291-4a5c-a6f2-825dc77bdd0e/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/46b2822a-f291-4a5c-a6f2-825dc77bdd0e', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 146.2}', 'completed', '2026-08-05 08:34:46.563062', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('4f4b6d73-a045-486c-a98c-5f7afa09ad85', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/b6d35e2b-e5d7-403d-916e-2b0aa9b3ef74/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/b6d35e2b-e5d7-403d-916e-2b0aa9b3ef74', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 163.0}', 'completed', '2026-08-05 08:34:47.462289', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('cebb777b-62e7-46b6-a0b2-cd4a991bd049', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/dc947bca-a7b7-4559-999d-3c9d5fd8bdc8/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/dc947bca-a7b7-4559-999d-3c9d5fd8bdc8', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 156.6}', 'completed', '2026-08-05 08:34:48.47251', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('4af002f0-7f18-47a3-bd6f-f70f3afa88cc', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/2cd39f42-6b26-4b9c-a981-0b49fcd644a8/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/2cd39f42-6b26-4b9c-a981-0b49fcd644a8', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 144.4}', 'completed', '2026-08-05 08:34:50.520902', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('faa79172-13a9-4a1e-8026-e2917b21fdec', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/65adaa36-1bfa-4085-8c68-aff9ea4d78d9/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/65adaa36-1bfa-4085-8c68-aff9ea4d78d9', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 161.4}', 'completed', '2026-08-05 08:34:51.315272', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ee195396-c5f5-40bd-8649-736a231084bf', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/e511633f-51c2-49cb-9cf1-75f2f6a2d75d/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/e511633f-51c2-49cb-9cf1-75f2f6a2d75d', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 159.4}', 'completed', '2026-08-05 08:34:52.375357', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('74cd5752-46ba-400d-996e-0f1900167ec3', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/5c9ab7e9-3a91-4b26-819a-04cde58e68dc/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/5c9ab7e9-3a91-4b26-819a-04cde58e68dc', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 140.2}', 'completed', '2026-08-05 08:34:54.15764', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('53869e4d-74af-4713-a0d8-caad28f01874', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/7efb9da1-bcc9-4132-a4af-e03c975893a8/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/7efb9da1-bcc9-4132-a4af-e03c975893a8', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 137.0}', 'completed', '2026-08-05 08:34:54.990365', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('e13e0bd3-8f89-4f92-9181-1d3ecdd0cd57', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/8b5d05a5-b79b-4170-b254-e980aa0d6a45/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/8b5d05a5-b79b-4170-b254-e980aa0d6a45', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 229.1}', 'completed', '2026-08-05 08:34:55.995083', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('87a178ec-b4d1-4059-adf1-63c6611e02cd', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/e73ac3fe-92c5-430a-81e1-425bff86dc01/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/e73ac3fe-92c5-430a-81e1-425bff86dc01', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 195.7}', 'completed', '2026-08-05 08:36:27.685047', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('45919432-ec50-4944-9f58-3ccc5ba42304', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/87b00e9e-c5a5-444e-a033-dc9e289611b0/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/87b00e9e-c5a5-444e-a033-dc9e289611b0', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 158.1}', 'completed', '2026-08-05 08:36:32.36624', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('d4664b26-7e7e-424b-ba01-3fcee3c53315', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/c492f1f0-47b0-4e86-a1bf-72fbfd3f9ca1/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/c492f1f0-47b0-4e86-a1bf-72fbfd3f9ca1', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 233.2}', 'completed', '2026-08-05 08:36:39.91661', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('27b52008-878c-451c-a916-0fbfe06d91e7', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/4f948f3b-fd91-451c-945e-ad20226b5976/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/4f948f3b-fd91-451c-945e-ad20226b5976', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 131.3}', 'completed', '2026-08-05 08:34:58.707464', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('09ad32ee-6dad-4f3f-bb2d-a87bb6562824', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/426cc6af-4e71-4a95-be88-b71d13168803/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/426cc6af-4e71-4a95-be88-b71d13168803', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 136.1}', 'completed', '2026-08-05 08:34:59.457666', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('9cdd685f-35bf-48e8-98da-d16b12268590', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/80f2bd7e-fdc3-447e-81b2-8e5a93b1cd09/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/80f2bd7e-fdc3-447e-81b2-8e5a93b1cd09', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 134.9}', 'completed', '2026-08-05 08:35:00.153415', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('516c1941-d49f-4d68-9585-6c4e6ebe3057', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/b2c55539-1481-4b2f-8f53-14b9e518ceb5/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/b2c55539-1481-4b2f-8f53-14b9e518ceb5', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 132.2}', 'completed', '2026-08-05 08:35:01.753883', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('8a5dc085-3a4e-46a1-814b-545eca4b1b3c', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/b56f41e7-58e2-44f2-a420-6d842a267a68/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/b56f41e7-58e2-44f2-a420-6d842a267a68', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 139.9}', 'completed', '2026-08-05 08:35:02.49164', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ccef1708-aea9-4931-bb49-2dc0041d75ba', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/df827a90-8975-4776-80dd-d497ea6f416c/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/df827a90-8975-4776-80dd-d497ea6f416c', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 135.6}', 'completed', '2026-08-05 08:35:03.686965', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('d459e54b-1ff5-4447-b86e-da5cf4bc56c9', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/a83c280c-fba7-4ebb-a17d-f66adeef080f/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/a83c280c-fba7-4ebb-a17d-f66adeef080f', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 136.8}', 'completed', '2026-08-05 08:35:04.539395', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('084e7a29-15e0-44ae-868d-5966fca1d043', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/1e7d2a97-5568-4e30-b720-74afa6170965/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/1e7d2a97-5568-4e30-b720-74afa6170965', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 135.6}', 'completed', '2026-08-05 08:35:06.227488', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('1912d37e-e937-43b0-953e-ea3d892fab73', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/aefe98de-7858-4544-8b1a-ba96a0df0ae2/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/aefe98de-7858-4544-8b1a-ba96a0df0ae2', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 126.3}', 'completed', '2026-08-05 08:35:07.353284', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('48506cee-1981-4eb5-a245-63d424eba165', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/89c8519d-3757-4fae-a03f-d9e4d91cb5c5/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/89c8519d-3757-4fae-a03f-d9e4d91cb5c5', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 125.4}', 'completed', '2026-08-05 08:35:09.056141', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('adb686b5-f48c-4f94-9683-36c846d3af7e', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/43c2b10b-c83b-4a49-8972-12016a88fd91/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/43c2b10b-c83b-4a49-8972-12016a88fd91', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 136.2}', 'completed', '2026-08-05 08:35:09.80979', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('9525571f-4a41-4bf6-be85-cd551cd84d39', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/bbe10d8a-10d2-4df3-b8f9-63e3145482dd/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/bbe10d8a-10d2-4df3-b8f9-63e3145482dd', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 201.0}', 'completed', '2026-08-05 08:35:10.692632', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('550a9dbd-0e3d-42e7-8f0b-d5c24d39f09c', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/777a5b17-b694-42fb-8433-c9cda38348b7/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/777a5b17-b694-42fb-8433-c9cda38348b7', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 161.8}', 'completed', '2026-08-05 08:35:12.011814', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('bec537ad-c39b-45cb-8464-d1362a1756c6', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/4361ac87-1e1f-43e6-b00f-3c08aeeb1fd7/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/4361ac87-1e1f-43e6-b00f-3c08aeeb1fd7', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 150.5}', 'completed', '2026-08-05 08:35:14.698401', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ba77c693-0486-4a53-9817-ee9aada1ace9', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/6e92689c-1da6-4dff-bf3e-477114961d26/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/6e92689c-1da6-4dff-bf3e-477114961d26', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 162.8}', 'completed', '2026-08-05 08:35:23.674374', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('4141d6f4-99e3-44be-b4d8-a65996e67f4c', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/b056e243-6e05-440f-9453-817f9efdf74b/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/b056e243-6e05-440f-9453-817f9efdf74b', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 178.2}', 'completed', '2026-08-05 08:35:30.944123', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('d13cf68e-91f2-433f-aed5-833da0ae4086', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/a726d6d3-691d-4d78-a5a9-44d46797be2c/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/a726d6d3-691d-4d78-a5a9-44d46797be2c', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 151.3}', 'completed', '2026-08-05 08:35:36.261845', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ffa67cef-6346-4642-a0a1-41dd6fd38508', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/e1968362-eccb-413e-b1db-3cbd4f5860e2/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/e1968362-eccb-413e-b1db-3cbd4f5860e2', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 149.8}', 'completed', '2026-08-05 08:35:37.151673', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('f53a1f9f-917c-4f30-a9af-dd714539253d', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/517dd007-c1e1-4d52-9f4d-6a8e04dfd551/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/517dd007-c1e1-4d52-9f4d-6a8e04dfd551', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 156.2}', 'completed', '2026-08-05 08:35:37.926256', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('c822108a-6950-4dd7-998f-ff24ed50f759', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/6b29a1ff-a775-4c7b-b9b6-bf24596924ef/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/6b29a1ff-a775-4c7b-b9b6-bf24596924ef', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 139.8}', 'completed', '2026-08-05 08:35:39.006616', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('775246ae-8d3d-4a82-852c-8fa4c5529684', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/93118147-cc60-4238-89df-b36543de730d/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/93118147-cc60-4238-89df-b36543de730d', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 146.9}', 'completed', '2026-08-05 08:35:39.805307', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('97236950-d556-46bb-beca-304e5d31f05c', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/4d962ddb-c826-45ef-96c3-2cc920518575/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/4d962ddb-c826-45ef-96c3-2cc920518575', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 166.5}', 'completed', '2026-08-05 08:35:41.148826', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('4997f811-4325-4c8b-b447-946aa8b55f50', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/232f0c2f-cfc5-4906-87f4-87a2659ee10a/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/232f0c2f-cfc5-4906-87f4-87a2659ee10a', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 155.9}', 'completed', '2026-08-05 08:35:43.520515', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('987ed4ac-f691-4d00-9acc-8f7d2932bae3', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/b5b560ee-1f97-472e-a727-b5eb554901f9/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/b5b560ee-1f97-472e-a727-b5eb554901f9', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 151.0}', 'completed', '2026-08-05 08:35:46.252908', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ac6269c6-2362-47f4-86e3-0b1324532a15', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/b0f7ce20-5468-4965-b8cc-a643bf28a080/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/b0f7ce20-5468-4965-b8cc-a643bf28a080', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 138.5}', 'completed', '2026-08-05 08:35:47.262422', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('5dc59340-4e38-49af-8652-da719d87d18d', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/c12b0138-93b6-4b3d-9292-782a5a9abfcf/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/c12b0138-93b6-4b3d-9292-782a5a9abfcf', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 138.2}', 'completed', '2026-08-05 08:35:51.627162', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('b5bc9105-db1c-4016-aa93-db4a8dd9a448', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/d0b6e0a2-b4ca-4c16-a551-b4659876315c/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/d0b6e0a2-b4ca-4c16-a551-b4659876315c', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 126.9}', 'completed', '2026-08-05 08:35:53.420258', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('2adb479d-8e0e-4ef6-998c-349eb1cccb55', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/541f9d1a-1bad-42f8-b9f1-61752a8f4b0e/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/541f9d1a-1bad-42f8-b9f1-61752a8f4b0e', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 138.2}', 'completed', '2026-08-05 08:35:54.144369', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('803705fb-dc68-4c4b-bc89-0e62e94bf8ec', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/b57dcba0-8b18-49e6-915e-5a34ad86b715/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/b57dcba0-8b18-49e6-915e-5a34ad86b715', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 129.7}', 'completed', '2026-08-05 08:35:55.030135', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('e30cc45c-dff8-4af5-bb81-a1bbe34d897a', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/aefffc97-a62d-462a-80d7-71da0d48f511/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/aefffc97-a62d-462a-80d7-71da0d48f511', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 1468.5}', 'completed', '2026-08-05 08:35:55.950268', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('485979c2-8d3d-4e94-820a-514bbe5248dd', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/7e31dc58-414d-44ea-8fa1-9bb5d0b0d9c4/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/7e31dc58-414d-44ea-8fa1-9bb5d0b0d9c4', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 150.5}', 'completed', '2026-08-05 08:35:58.211776', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('adfc9773-5b4c-425a-a3dc-43b93002d79b', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/42d2e3e8-5ef3-47be-959c-602b36e48897/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/42d2e3e8-5ef3-47be-959c-602b36e48897', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 135.0}', 'completed', '2026-08-05 08:35:59.044508', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('57b5ba77-5df5-432d-a043-a7f05bf0cd32', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/03155776-bc0d-4b15-950d-feb855819c69/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/03155776-bc0d-4b15-950d-feb855819c69', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 139.7}', 'completed', '2026-08-05 08:36:00.008978', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('1fabfdfc-d7a1-43fa-8f61-4a07628b93f6', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/7089b6a2-8ddf-4204-92fa-b246d6d7a0a3/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/7089b6a2-8ddf-4204-92fa-b246d6d7a0a3', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 144.2}', 'completed', '2026-08-05 08:36:00.805283', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('2e4aeaeb-85bd-43ba-bfd4-ac04cd40f0c8', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/4344e95b-13ee-4070-ba77-a3736dd79dac/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/4344e95b-13ee-4070-ba77-a3736dd79dac', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 136.0}', 'completed', '2026-08-05 08:36:01.756191', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('a6dda4e4-088e-4537-be35-59b0ecbe412d', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/e3829868-5ae1-4230-921d-5f6294a8e064/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/e3829868-5ae1-4230-921d-5f6294a8e064', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 136.8}', 'completed', '2026-08-05 08:36:03.089974', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('844633f2-1239-4532-97e2-1d4c28bfb75f', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/a0a749d0-f02f-4fce-aaf0-c91533d6d65d/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/a0a749d0-f02f-4fce-aaf0-c91533d6d65d', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 138.1}', 'completed', '2026-08-05 08:36:03.835223', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('38661dd3-3db7-4c93-a2b3-fac4816e84c0', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/3bbec280-3148-4084-b435-e718fa1ce740/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/3bbec280-3148-4084-b435-e718fa1ce740', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 133.6}', 'completed', '2026-08-05 08:36:06.03968', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('2cf2db75-2b85-47f7-ac16-38719430ea23', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/51765d5e-037d-4072-9cd9-21a7313ac608/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/51765d5e-037d-4072-9cd9-21a7313ac608', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 1635.8}', 'completed', '2026-08-05 08:36:07.724454', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('e13a96f7-662e-4d65-9391-89c80a4f4f9d', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/624e8fb0-f3e6-4071-9aee-a1fad369a39c/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/624e8fb0-f3e6-4071-9aee-a1fad369a39c', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 141.9}', 'completed', '2026-08-05 08:36:10.839904', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('9023575a-0308-4f7c-8c93-74812d02b4be', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/d6e7905e-5b3f-499b-977b-cb79410328cc/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/d6e7905e-5b3f-499b-977b-cb79410328cc', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 154.8}', 'completed', '2026-08-05 08:36:12.604434', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('49633812-83de-4247-a131-e8d29a2728c5', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/53921a26-54c5-4ae2-9cfb-189eb0a1ecde/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/53921a26-54c5-4ae2-9cfb-189eb0a1ecde', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 132.5}', 'completed', '2026-08-05 08:36:13.724224', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('6265ef2f-2ea1-41c2-88d0-df2274868cd2', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/5b23234d-ff4e-4495-a813-bd0c41871f0a/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/5b23234d-ff4e-4495-a813-bd0c41871f0a', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 130.0}', 'completed', '2026-08-05 08:36:14.609223', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('729f1279-40fa-481d-9a0d-9d2ccd543556', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/202adfdd-8512-44ac-bb2d-01f7ba0fc2f7/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/202adfdd-8512-44ac-bb2d-01f7ba0fc2f7', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 145.0}', 'completed', '2026-08-05 08:36:15.324318', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('ffd825bb-f617-44d5-ad30-3aeeafcaba1f', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/f7a46e9f-bed4-4f2a-bf10-b9302139c5b0/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/f7a46e9f-bed4-4f2a-bf10-b9302139c5b0', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 137.2}', 'completed', '2026-08-05 08:36:16.188206', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('26fa247f-40d1-42e2-aa57-300e2d4669b7', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/c51d3d95-96be-4b72-9fcd-52fc11a80037/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/c51d3d95-96be-4b72-9fcd-52fc11a80037', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 158.0}', 'completed', '2026-08-05 08:36:17.612936', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('9b92b5f3-1d43-473b-aa63-8487bde15373', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/a0f272e2-3023-4dc4-b845-7378a9bb55e8/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/a0f272e2-3023-4dc4-b845-7378a9bb55e8', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 147.6}', 'completed', '2026-08-05 08:36:18.402648', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('9345715e-4834-4050-9bad-49f382649299', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/33d426fe-1e28-4d41-a021-62dd4fcb6efa/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/33d426fe-1e28-4d41-a021-62dd4fcb6efa', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 133.4}', 'completed', '2026-08-05 08:36:19.224034', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('6fedf0ae-d34b-4163-b009-013dd1399124', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/2de85fd4-b498-4e1a-9203-562a5222e716/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/2de85fd4-b498-4e1a-9203-562a5222e716', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 148.7}', 'completed', '2026-08-05 08:36:20.320414', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('fe4392b7-3bdb-49e9-9ad4-4adb4341a769', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/4fceab17-75af-48d4-88a0-e09bf49194be/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/4fceab17-75af-48d4-88a0-e09bf49194be', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 185.6}', 'completed', '2026-08-05 08:36:21.098989', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('914548b5-f21b-4387-b272-fd7f2343fbcd', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/21717036-4d49-43e5-b5cf-1bddab97f3f3/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/21717036-4d49-43e5-b5cf-1bddab97f3f3', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 166.9}', 'completed', '2026-08-05 08:36:22.147944', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('970e3db9-7143-4875-8b40-1365ab20e93d', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/f42d7933-b3e4-49b1-b31d-b0728d213094/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/f42d7933-b3e4-49b1-b31d-b0728d213094', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 173.9}', 'completed', '2026-08-05 08:36:23.758874', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('b1e8b509-079d-435c-b8e8-e156fac8a3e1', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/956e7a76-4669-4e64-ab2e-e8bf09cff286/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/956e7a76-4669-4e64-ab2e-e8bf09cff286', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 150.8}', 'completed', '2026-08-05 08:36:25.786356', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('4e3804d7-213b-4a8e-99c1-80310bf56f27', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/3acefef9-413f-420b-9181-0d81e86cc535/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/3acefef9-413f-420b-9181-0d81e86cc535', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 183.2}', 'completed', '2026-08-05 08:36:29.006388', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('4965ae35-8391-4557-822d-4901bc3fc184', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/fb05f149-da7a-4047-81ac-5406256719d5/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/fb05f149-da7a-4047-81ac-5406256719d5', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 182.2}', 'completed', '2026-08-05 08:36:29.968176', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('0a46ec23-56de-4b3f-83d4-0276418583df', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/7c6d2dd9-65af-458a-aa41-b85d724e1d3d/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/7c6d2dd9-65af-458a-aa41-b85d724e1d3d', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 167.5}', 'completed', '2026-08-05 08:36:30.942385', 1);
INSERT INTO "public"."detection_tasks" ("id", "model_id", "input_path", "output_path", "parameters", "status", "created_at", "owner_id") VALUES ('89f6d441-33d3-425b-9f41-6601b5f6e417', '58a2628b-1d47-4190-8db3-9c0e673e95ba', '/Volumes/others/PycharmProjects/TrainEye/app/static/uploads/c2ed4cda-cf9f-470a-af01-eef97d9f15c7/input.jpg', '/Volumes/others/PycharmProjects/TrainEye/app/static/results/c2ed4cda-cf9f-470a-af01-eef97d9f15c7', '{"conf_thres": 0.25, "iou_thres": 0.45, "inference_time_ms": 320.5}', 'completed', '2026-08-05 08:36:47.777453', 1);
COMMIT;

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
-- Records of image_annotations
-- ----------------------------
BEGIN;
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('b781406b-7a39-4356-9add-6d9cc3c31715', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '20250119112132-759039d3709da7f777a51ce06ab47377.jpg', '20250119112132-759039d3709da7f777a51ce06ab47377.jpg', '[]', 'f', '2026-08-06 03:29:39.029231', '2026-08-06 03:29:39.029243');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('72cc6fd9-c76f-405f-ac68-be99b12c1685', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '作业现场未设安全围栏-网状围栏 (128).jpg', '作业现场未设安全围栏-网状围栏 (128).jpg', '[]', 'f', '2026-08-06 03:29:39.035881', '2026-08-06 03:29:39.035892');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('b2aba04a-2f80-43be-a730-e9afe1d91ea0', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '20250103153705-8ec8cf1221d78940c1e1c4da6e6ffbc.jpg', '20250103153705-8ec8cf1221d78940c1e1c4da6e6ffbc.jpg', '[]', 'f', '2026-08-06 03:29:39.042565', '2026-08-06 03:29:39.042576');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('6b3bfc32-1a51-49e9-a077-540edfe40a96', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '作业现场未设安全围栏-网状围栏 (115).jpg', '作业现场未设安全围栏-网状围栏 (115).jpg', '[]', 'f', '2026-08-06 03:29:39.064431', '2026-08-06 03:29:39.064441');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('ffa84d3b-a9af-415a-ae85-60d1f06a485d', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '作业现场未设安全围栏-网状围栏 (180).jpg', '作业现场未设安全围栏-网状围栏 (180).jpg', '[]', 'f', '2026-08-06 03:29:39.075963', '2026-08-06 03:29:39.075973');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('ee214402-ca3f-45e4-aaf7-64ae2ba01485', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '20250118131202-b0cff982798ae4797673f1e6fadb33a1.jpg', '20250118131202-b0cff982798ae4797673f1e6fadb33a1.jpg', '[]', 'f', '2026-08-06 03:29:39.081386', '2026-08-06 03:29:39.081396');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('8b8cacd0-5c54-40fc-97a5-d4c9d5a8e696', '0da55ec5-5c4e-41f3-804e-7e798534a86e', '9afdc4fd-test.jpeg', '9afdc4fd-test.jpeg', '[{"class_id": 1, "x_center": 0.672726, "y_center": 0.638868, "width": 0.112937, "height": 0.361347}, {"class_id": 1, "x_center": 0.606209, "y_center": 0.486563, "width": 0.090183, "height": 0.307349}, {"class_id": 0, "x_center": 0.904279, "y_center": 0.530574, "width": 0.121449, "height": 0.054094}, {"class_id": 0, "x_center": 0.506238, "y_center": 0.461896, "width": 0.049751, "height": 0.042751}]', 't', '2026-08-04 07:38:16.928577', '2026-08-05 09:18:58.54439');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('ac736777-4c30-409c-b83c-a525982439be', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '20250117071637-42690f154212594e9611f4959ac6f212.jpg', '20250117071637-42690f154212594e9611f4959ac6f212.jpg', '[]', 'f', '2026-08-06 03:29:39.086796', '2026-08-06 03:29:39.086807');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('113a160b-8cc5-4c5f-8a57-d8f4fc600f10', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '作业现场未设安全围栏-网状围栏 (8).jpg', '作业现场未设安全围栏-网状围栏 (8).jpg', '[]', 'f', '2026-08-06 03:29:39.092288', '2026-08-06 03:29:39.092298');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('eb26eb46-8550-401a-84d4-de9be44b8ab9', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '作业现场未设安全围栏-网状围栏 (1).jpg', '作业现场未设安全围栏-网状围栏 (1).jpg', '[{"class_id": 0, "x_center": 0.436712, "y_center": 0.532158, "width": 0.154748, "height": 0.719917, "keypoints": [{"x": 0.414438, "y": 0.394191, "v": 1}, {"x": 0.421472, "y": 0.344398, "v": 1}]}, {"class_id": 0, "x_center": 0.430851, "y_center": 0.458506, "width": 0.098476, "height": 0.381743, "keypoints": [{"x": 0.447263, "y": 0.5, "v": 1}]}]', 't', '2026-08-06 03:29:39.01554', '2026-08-06 03:33:58.906171');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('7c271006-0a45-4822-b2f7-2e0db3a41762', '0da55ec5-5c4e-41f3-804e-7e798534a86e', 'e6976f11-3.jpeg', 'e6976f11-3.jpeg', '[{"class_id": 1, "x_center": 0.405881, "y_center": 0.575038, "width": 0.254881, "height": 0.762589}, {"class_id": 1, "x_center": 0.690889, "y_center": 0.590276, "width": 0.258134, "height": 0.748008}, {"class_id": 0, "x_center": 0.418303, "y_center": 0.569869, "width": 0.188716, "height": 0.63901}]', 't', '2026-08-04 07:38:16.900476', '2026-08-06 03:19:06.932925');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('0a79403d-f1dd-4ef2-b307-4217bf75d69b', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '作业现场未设安全围栏-网状围栏 (116).jpg', '作业现场未设安全围栏-网状围栏 (116).jpg', '[]', 'f', '2026-08-06 03:29:38.995994', '2026-08-06 03:29:38.996006');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('b001bbc6-a428-44c4-b471-118ca4157769', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '作业现场未设安全围栏-网状围栏 (68).jpg', '作业现场未设安全围栏-网状围栏 (68).jpg', '[]', 'f', '2026-08-06 03:29:39.022694', '2026-08-06 03:29:39.022705');
INSERT INTO "public"."image_annotations" ("id", "project_id", "image_path", "image_name", "annotations", "is_completed", "created_at", "updated_at") VALUES ('9bbf10da-f1bd-426c-b675-8bcc7bbdc158', 'ae8ef72a-2b36-4e37-9a39-5531083f5497', '20250107093742-edf0b05b433a402a662df24d324f36.jpg', '20250107093742-edf0b05b433a402a662df24d324f36.jpg', '[{"class_id": 0, "x_center": 0.787474, "y_center": 0.650651, "width": 0.076656, "height": 0.399807, "keypoints": [{"x": 0.801411, "y": 0.478534, "v": 1}, {"x": 0.758728, "y": 0.566522, "v": 1}, {"x": 0.819704, "y": 0.609744, "v": 1}]}, {"class_id": 0, "x_center": 0.783119, "y_center": 0.598939, "width": 0.038328, "height": 0.148191, "keypoints": []}]', 'f', '2026-08-06 03:29:39.069969', '2026-08-06 03:31:01.062162');
COMMIT;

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
-- Records of models
-- ----------------------------
BEGIN;
INSERT INTO "public"."models" ("id", "name", "description", "path", "type", "task", "created_at", "updated_at", "source", "owner_id") VALUES ('0a33e913-8a55-49b9-9760-43798f01f21c', 'yolo11n', '默认预置模型 yolo11n.pt', '/Volumes/others/PycharmProjects/TrainEye/models/yolo11n.pt', 'yolov11n', 'detect', '2026-08-04 01:36:14.017035', '2026-08-04 01:36:14.017041', 'default', 1);
INSERT INTO "public"."models" ("id", "name", "description", "path", "type", "task", "created_at", "updated_at", "source", "owner_id") VALUES ('58a2628b-1d47-4190-8db3-9c0e673e95ba', 'yolov8n', '默认预置模型 yolov8n.pt', '/Volumes/others/PycharmProjects/TrainEye/models/yolov8n.pt', 'yolov8n', 'detect', '2026-08-04 01:36:14.071279', '2026-08-04 01:36:14.071313', 'default', 1);
INSERT INTO "public"."models" ("id", "name", "description", "path", "type", "task", "created_at", "updated_at", "source", "owner_id") VALUES ('30d0b16d-7672-4e7d-985c-ca936acbbb55', 'yolov8x', 'YOLOv8x 是 Ultralytics YOLOv8 系列中参数量最大、精度最高的"extra large"变体，2023 年 1 月 10 日发布，定位是"用算力换精度"——在服务器 GPU 上追求极致 mAP 的场景下使用，不适合边缘实时部署。', '/Volumes/others/PycharmProjects/TrainEye/app/static/models/fc2edf4d-396a-42d1-81da-43e8f24f71d4.pt', 'yolov8x', 'detect', '2026-08-06 02:39:10.087026', '2026-08-06 02:39:10.087034', 'upload', 1);
COMMIT;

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
-- Records of training_tasks
-- ----------------------------
BEGIN;
INSERT INTO "public"."training_tasks" ("id", "name", "dataset_id", "model_id", "output_model_id", "parameters", "hardware_config", "status", "start_time", "end_time", "log_path", "tensorboard_path", "process_id", "last_checkpoint", "owner_id") VALUES ('20cb4450-16d5-40ee-8aaa-9dbe92b39464', '测试训练', 'b52fc825-cf66-4c9d-8a5b-c35017d29ad2', NULL, NULL, '{"epochs": 100, "batch_size": 16, "lr0": 0.01, "img_size": 640, "task_type": "detect", "dataset_path": "/Volumes/others/PycharmProjects/TrainEye/app/static/datasets/39bbc9de-83f0-45e8-9936-4482696ccb9a/dataset.yaml", "output_dir": "/Volumes/others/PycharmProjects/TrainEye/app/static/models/training_20cb4450-16d5-40ee-8aaa-9dbe92b39464"}', '{"device_type": "cpu", "cpu_cores": 8, "gpu_memory": null, "gpu_index": null, "gpu_indices": null, "auto_select_gpu": null, "ascend_memory": null, "ascend_index": null, "memory": null}', 'completed', '2026-08-04 17:49:30.437404', '2026-08-04 17:55:47.965915', NULL, '/Volumes/others/PycharmProjects/TrainEye/logs/tensorboard/20cb4450-16d5-40ee-8aaa-9dbe92b39464', '23137', NULL, 1);
INSERT INTO "public"."training_tasks" ("id", "name", "dataset_id", "model_id", "output_model_id", "parameters", "hardware_config", "status", "start_time", "end_time", "log_path", "tensorboard_path", "process_id", "last_checkpoint", "owner_id") VALUES ('1f8f4f21-63fd-4e7e-b9e7-b9b2888c5f64', '任务2', 'b52fc825-cf66-4c9d-8a5b-c35017d29ad2', NULL, NULL, '{"epochs": 100, "batch_size": 16, "lr0": 0.01, "img_size": 640, "task_type": "detect", "dataset_path": "/Volumes/others/PycharmProjects/TrainEye/app/static/datasets/39bbc9de-83f0-45e8-9936-4482696ccb9a/dataset.yaml"}', '{"device_type": "cpu", "cpu_cores": 8, "gpu_memory": null, "gpu_index": null, "gpu_indices": null, "auto_select_gpu": null, "ascend_memory": null, "ascend_index": null, "memory": null}', 'pending', NULL, NULL, NULL, NULL, NULL, NULL, 1);
COMMIT;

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
