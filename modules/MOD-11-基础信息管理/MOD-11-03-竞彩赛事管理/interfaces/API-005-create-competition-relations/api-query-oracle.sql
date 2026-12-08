-- API-005: POST /data-backend/relations/sporttery/competition (internal POST /relations/sporttery/competition)
-- Status: awaiting-review (static read-only SQL oracle, not executed against online DB)
-- Convention: MySQL / PyMySQL parameterized queries (%(name)s), flat SELECT only,
--             zero CTEs, <= 25 lines per statement, no scalar subqueries or wrapper queries.
-- Security: never embed real accounts, passwords, cookies, or tokens.

-- Q1: 受测来源号段下 r_sporttery_basic_data 全量快照（yield 前后对照成功新增、隔离保护、失败零写入，并独立构造预期 data）
SELECT
    r.relation_id,
    r.source_type,
    r.sport_id,
    r.sporttery_league_id,
    r.manual_competition_id,
    r.version,
    r.create_account,
    r.update_account,
    r.create_time,
    r.update_time
FROM r_sporttery_basic_data AS r
WHERE r.sporttery_league_id IN %(league_ids)s
ORDER BY r.relation_id ASC;

-- Q2a: 非目标表对照——竞彩足球/篮球来源联赛表快照（验证匹配过程保持来源联赛名称与 update_time 不变）
SELECT
    1 AS sport_id,
    fl.league_id,
    fl.league_name,
    fl.league_full_name,
    fl.update_time
FROM sporttery_football_league AS fl
WHERE fl.league_id IN %(football_league_ids)s
UNION ALL
SELECT
    2 AS sport_id,
    bl.league_id,
    bl.league_name,
    bl.league_full_name,
    bl.update_time
FROM sporttery_basketball_league AS bl
WHERE bl.league_id IN %(basketball_league_ids)s
ORDER BY sport_id ASC, league_id ASC;

-- Q2b: 非目标表对照——标准化赛事表快照（验证不回写传统 nami_id_match_status / beitai_id_match_status 及更新时间）
SELECT
    c.competition_id,
    c.sport_id,
    c.short_name_zh,
    c.nami_id_match_status,
    c.beitai_id_match_status,
    c.update_time
FROM m_competition AS c
WHERE c.competition_id BETWEEN %(min_competition_id)s AND %(max_competition_id)s
ORDER BY c.competition_id ASC;

-- Q2c: 非目标表对照——传统关系表 r_basic_data 计数快照（验证竞彩匹配不写入传统供应商关系）
SELECT
    COUNT(*) AS legacy_relation_count
FROM r_basic_data AS rb
WHERE rb.manual_competition_id BETWEEN %(min_competition_id)s AND %(max_competition_id)s;

-- Q3: audit_r_sporttery_basic_data Envers 审计表快照（按既有 @Audited 通用设计断言成功新增 revtype=0 修订，暴露 §7.1.1 偏差 #2）
SELECT
    a.relation_id,
    a.rev,
    a.revtype,
    a.source_type,
    a.sport_id,
    a.sporttery_league_id,
    a.manual_competition_id,
    a.version,
    a.create_account,
    a.update_account
FROM audit_r_sporttery_basic_data AS a
WHERE a.sporttery_league_id IN %(league_ids)s
ORDER BY a.relation_id ASC, a.rev ASC;

-- Q4a: toto_operation_record 请求前最大主键游标（规避 BFF 与 MySQL 时钟差异）
SELECT
    MAX(o.record_id) AS max_record_id
FROM toto_operation_record AS o;

-- Q4b: BFF 操作日志增量全列查询（不依赖恒为 NULL 的 operation_key1/2/3；用于 TP 35/36 全列核验与暴露 TP 22 §7.1.1 偏差 #1）
SELECT
    o.record_id,
    o.operation_module,
    o.operation_type,
    o.operation_code,
    o.result,
    o.account,
    o.account_user,
    o.rdc_id,
    o.rdc_name,
    o.operation_time,
    o.operation_role_id,
    o.operation_role_name,
    o.ipaddress,
    o.error_detail
FROM toto_operation_record AS o
WHERE o.record_id > %(before_max_record_id)s
  AND o.operation_code = 'jcxxgl:jcssgl:match'
  AND o.account = %(login_account)s
ORDER BY o.record_id ASC;

-- Q5: 重复四元组只读巡检（辅助排查 §7.1.1 偏差 #3 实库缺少联合唯一索引风险，预期 0 行）
SELECT
    r.source_type,
    r.sport_id,
    r.sporttery_league_id,
    r.manual_competition_id,
    COUNT(*) AS dup_count
FROM r_sporttery_basic_data AS r
WHERE r.sporttery_league_id IN %(league_ids)s
GROUP BY
    r.source_type,
    r.sport_id,
    r.sporttery_league_id,
    r.manual_competition_id
HAVING COUNT(*) > 1;
