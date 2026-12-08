-- API-002: GET /data-backend/relations/sporttery/competition/candidates
-- Internal operation: GET /relations/sporttery/competition/candidates (listCandidates)
-- Status: awaiting-review (strictly read-only; aligned with single-API liuyi flat-SQL style)
-- Schema verification: checked via 2026-12-02 db_inspect.py local cache
--   (.cache/db-schema/tables/sporttery_football_league.json, sporttery_basketball_league.json,
--    r_sporttery_basic_data.json, m_competition.json) and 2026-10-26 DDL snapshot; not executed live.
-- Parameter notes:
--   like_pattern: strip queryString, lowercase (Locale.ROOT), escape '!' -> '!!', '%' -> '!%', '_' -> '!_',
--                 then wrap as '%<escaped>%' before binding to %(like_pattern)s.
--   Strictly SELECT only; never embed real credentials, accounts, or tokens.

-- Q1: 独立核对竞彩来源联赛存在性（按 sport_id 分表路由，不跨运动混查；返回 1 行存在，0 行不存在）
SELECT
    1 AS sport_id,
    f.league_id,
    f.league_name,
    f.league_full_name
FROM sporttery_football_league AS f
WHERE %(sport_id)s = 1
  AND f.league_id = %(sporttery_league_id)s
UNION ALL
SELECT
    2 AS sport_id,
    b.league_id,
    b.league_name,
    b.league_full_name
FROM sporttery_basketball_league AS b
WHERE %(sport_id)s = 2
  AND b.league_id = %(sporttery_league_id)s;

-- Q2: 独立候选并集、去重、matchStatus 判定、标准化 6 字段投影与全局排序
-- 注意：Python 脚本顶层常量 CANDIDATE_BASE_SQL 仅保留 SELECT ... FROM m_competition LEFT JOIN ... ON ...
-- （不含 WHERE / ORDER BY / LIMIT，满足 audit_test_module.py 规范）；WHERE / GROUP BY / ORDER BY 在函数内拼装。
-- c.competition_id 为 m_competition 主键，GROUP BY c.competition_id 兼容 MySQL 8.0 ONLY_FULL_GROUP_BY，
-- 并规避 SELECT DISTINCT 搭配 ORDER BY c.short_name_zh IS NULL ASC 的 3065 报错。
SELECT
    c.competition_id AS competitionId,
    c.sport_id AS sportId,
    c.short_name_zh AS shortNameZh,
    c.name_zh AS nameZh,
    c.name_en AS nameEn,
    MAX(IF(r.relation_id IS NOT NULL, 1, 0)) AS matchStatus
FROM m_competition AS c
LEFT JOIN r_sporttery_basic_data AS r
  ON r.manual_competition_id = c.competition_id
 AND r.source_type = 4
 AND r.sport_id = %(sport_id)s
 AND r.sporttery_league_id = %(sporttery_league_id)s
WHERE c.sport_id = %(sport_id)s
  AND (
      r.relation_id IS NOT NULL
      OR LOWER(c.short_name_zh) LIKE %(like_pattern)s ESCAPE '!'
      OR LOWER(c.name_zh) LIKE %(like_pattern)s ESCAPE '!'
      OR LOWER(c.name_en) LIKE %(like_pattern)s ESCAPE '!'
  )
GROUP BY c.competition_id
ORDER BY
    matchStatus DESC,
    c.short_name_zh IS NULL ASC,
    c.short_name_zh ASC,
    c.competition_id ASC;

-- Q3: 当前竞彩来源已有关系原始明细（用于交叉复核 TP 10 他来源不占用、TP 11 非竞彩隔离与 TP 12 孤立关系忽略）
SELECT
    r.relation_id,
    r.source_type,
    r.sport_id,
    r.sporttery_league_id,
    r.manual_competition_id,
    r.version,
    r.create_time,
    r.update_time
FROM r_sporttery_basic_data AS r
WHERE r.source_type = 4
  AND r.sport_id = %(sport_id)s
  AND r.sporttery_league_id = %(sporttery_league_id)s
ORDER BY r.relation_id ASC;

-- Q4: 人工只读巡检快照 —— 竞彩足球/篮球来源联赛表（TP 38 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT
    1 AS sport_id,
    f.league_id,
    f.league_name,
    f.league_full_name,
    f.select_sort_order,
    f.update_time
FROM sporttery_football_league AS f
WHERE f.league_id IN %(league_ids)s
UNION ALL
SELECT
    2 AS sport_id,
    b.league_id,
    b.league_name,
    b.league_full_name,
    b.select_sort_order,
    b.update_time
FROM sporttery_basketball_league AS b
WHERE b.league_id IN %(league_ids)s
ORDER BY sport_id ASC, league_id ASC;

-- Q5: 人工只读巡检快照 —— 竞彩赛事匹配关系表 r_sporttery_basic_data（TP 38 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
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
WHERE r.relation_id BETWEEN %(min_relation_id)s AND %(max_relation_id)s
ORDER BY r.relation_id ASC;

-- Q6: 人工只读巡检快照 —— 标准化赛事主表 m_competition（TP 38 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT
    c.competition_id,
    c.sport_id,
    c.short_name_zh,
    c.name_zh,
    c.name_en,
    c.jc_short_name,
    c.ctzc_short_name,
    c.update_time
FROM m_competition AS c
WHERE c.competition_id BETWEEN %(min_competition_id)s AND %(max_competition_id)s
ORDER BY c.competition_id ASC;
