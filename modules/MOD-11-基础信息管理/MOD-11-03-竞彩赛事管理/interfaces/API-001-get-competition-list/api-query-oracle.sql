-- API-001: GET /data-backend/sporttery/competition (internal GET /sporttery/competition · listCompetitions)
-- Status: awaiting-review (read-only MySQL 8.0+ / PyMySQL parameterized SQL oracle)
-- Convention: <= 1 CTE per query, <= 35 lines per statement, no scalar subqueries,
--             no COALESCE/NULLIF/JSON_OBJECT/REGEXP, strictly read-only.
-- Security: never embed real accounts, passwords, or tokens.

-- Q1: 主干查询、跨运动合并、全局排序与 1-based 分页（sportId 为空时两分支 UNION ALL，单选时只保留对应分支）
-- 动态条件片段（追加至各选定分支的 JOIN 之后、GROUP BY 之前/之后）：
--   WHERE  sportteryLeagueId        -> AND l.league_id = %s
--   WHERE  queryString (strip非空)  -> AND (INSTR(LOWER(l.league_name), LOWER(%s)) > 0 OR INSTR(LOWER(l.league_full_name), LOWER(%s)) > 0)
--   HAVING matchStatus = 1 / 0      -> HAVING COUNT(r.relation_id) > 0  或  HAVING COUNT(r.relation_id) = 0
SELECT
    1 AS sportId,
    td.dict_desc AS sportName,
    l.league_id AS sportteryLeagueId,
    l.league_name AS leagueName,
    l.league_full_name AS leagueFullName,
    IF(COUNT(r.relation_id) > 0, 1, 0) AS matchStatus,
    l.update_time AS updateTime
FROM sporttery_football_league AS l
LEFT JOIN toto_dict AS td ON td.dict_key = 'league_sport_id' AND td.dict_value = '1'
LEFT JOIN r_sporttery_basic_data AS r ON r.source_type = 4 AND r.sport_id = 1 AND r.sporttery_league_id = l.league_id
GROUP BY l.league_id, td.dict_desc, l.league_name, l.league_full_name, l.update_time
UNION ALL
SELECT
    2 AS sportId,
    td.dict_desc AS sportName,
    l.league_id AS sportteryLeagueId,
    l.league_name AS leagueName,
    l.league_full_name AS leagueFullName,
    IF(COUNT(r.relation_id) > 0, 1, 0) AS matchStatus,
    l.update_time AS updateTime
FROM sporttery_basketball_league AS l
LEFT JOIN toto_dict AS td ON td.dict_key = 'league_sport_id' AND td.dict_value = '2'
LEFT JOIN r_sporttery_basic_data AS r ON r.source_type = 4 AND r.sport_id = 2 AND r.sporttery_league_id = l.league_id
GROUP BY l.league_id, td.dict_desc, l.league_name, l.league_full_name, l.update_time
ORDER BY updateTime DESC, sportteryLeagueId DESC, sportId ASC
LIMIT %(page_size)s OFFSET %(page_offset)s;

-- Q2a: 足球分支独立总条数核对（WHERE 条件与 Q1 足球分支一致；matchStatus 过滤使用 EXISTS/NOT EXISTS；sportId 省略时与 Q2b 求和得 meta.totalElements）
SELECT COUNT(l.league_id) AS branchTotal
FROM sporttery_football_league AS l
WHERE 1 = 1;

-- Q2b: 篮球分支独立总条数核对（WHERE 条件与 Q1 篮球分支一致；matchStatus 过滤使用 EXISTS/NOT EXISTS；sportId=2 时单独执行）
SELECT COUNT(l.league_id) AS branchTotal
FROM sporttery_basketball_league AS l
WHERE 1 = 1;

-- Q3: 单条来源赛事摘要精确核对（RSU-007，以足球分支为例；篮球分支替换表名为 sporttery_basketball_league、sport_id=2、dict_value='2'）
SELECT
    1 AS sportId,
    td.dict_desc AS sportName,
    l.league_id AS sportteryLeagueId,
    l.league_name AS leagueName,
    l.league_full_name AS leagueFullName,
    IF(COUNT(r.relation_id) > 0, 1, 0) AS matchStatus,
    l.update_time AS updateTime
FROM sporttery_football_league AS l
LEFT JOIN toto_dict AS td ON td.dict_key = 'league_sport_id' AND td.dict_value = '1'
LEFT JOIN r_sporttery_basic_data AS r ON r.source_type = 4 AND r.sport_id = 1 AND r.sporttery_league_id = l.league_id
WHERE l.league_id = %(sporttery_league_id)s
GROUP BY l.league_id, td.dict_desc, l.league_name, l.league_full_name, l.update_time;

-- Q4a: 足球来源联赛基线区间人工只读巡检快照（TP 39 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT league_id, league_name, league_full_name, league_color, select_sort_order, create_time, update_time
FROM sporttery_football_league
WHERE league_id BETWEEN %(min_league_id)s AND %(max_league_id)s OR league_id IN (3911030101, 3911030102, 3911030103)
ORDER BY league_id ASC;

-- Q4b: 篮球来源联赛基线区间人工只读巡检快照（TP 39 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT league_id, league_name, league_full_name, league_color, select_sort_order, create_time, update_time
FROM sporttery_basketball_league
WHERE league_id BETWEEN %(min_league_id)s AND %(max_league_id)s OR league_id IN (3911030101, 3911030102, 3911030103)
ORDER BY league_id ASC;

-- Q4c: 竞彩赛事关系基线区间人工只读巡检快照（TP 39 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT relation_id, source_type, sport_id, sporttery_league_id, manual_competition_id, version, create_account, update_account, create_time, update_time
FROM r_sporttery_basic_data
WHERE relation_id BETWEEN %(min_relation_id)s AND %(max_relation_id)s
ORDER BY relation_id ASC;
