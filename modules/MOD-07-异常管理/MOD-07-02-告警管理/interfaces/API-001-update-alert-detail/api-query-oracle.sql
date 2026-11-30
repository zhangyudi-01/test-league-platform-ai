-- API-001: POST /data-backend/monitor/attribution-desc (internal POST /monitor/attribution-desc)
-- Status: ready (aligned with single-API liuyi style: Q1 baseline snapshot & Q2 single-row restore)
-- Convention: MySQL / PyMySQL parameterized queries (%s or %(name)s); flat SELECT only,
--             no scalar subqueries, no COALESCE/NULLIF/JSON_OBJECT/REGEXP, no write/lock side effects.
-- Security: never embed real accounts, passwords, or tokens.

-- Q1: task 基线号段快照（一次查询同时覆盖目标行持久化、非目标列不变性、相邻对照任务B隔离及写失败零变更）
SELECT
    t.task_id,
    t.event_id,
    t.task_name,
    t.task_type,
    t.task_role,
    t.confirm_result,
    t.confirm_time,
    t.confirm_account,
    t.task_status,
    t.attribution_title,
    t.attribution_desc,
    t.task_remark,
    t.task_detail,
    t.create_account,
    t.update_account,
    t.create_time,
    t.update_time
FROM task AS t
WHERE t.task_id BETWEEN %(min_task_id)s AND %(max_task_id)s
ORDER BY t.task_id ASC;

-- Q2: 单条基线任务原行读取（供二次请求后在 finally 内精确还原）
SELECT
    t.task_id,
    t.event_id,
    t.task_name,
    t.task_type,
    t.task_role,
    t.confirm_result,
    t.confirm_time,
    t.confirm_account,
    t.task_status,
    t.attribution_title,
    t.attribution_desc,
    t.task_remark,
    t.task_detail,
    t.create_account,
    t.update_account,
    t.create_time,
    t.update_time
FROM task AS t
WHERE t.task_id = %(task_id)s;
