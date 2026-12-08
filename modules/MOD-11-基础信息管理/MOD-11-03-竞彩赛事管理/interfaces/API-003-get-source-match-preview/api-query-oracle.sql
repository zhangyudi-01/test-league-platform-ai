-- API-003: GET /data-backend/relations/sporttery/competition/source-matches
--          (internal GET /relations/sporttery/competition/source-matches · listSourceMatches_1)
-- Status: awaiting-review (read-only independent SQL oracle)
-- Schema baseline: 2026-12-02 cached test2_newgoal metadata (.cache/db-schema/tables/)
-- Convention: MySQL 8.0+ / PyMySQL named parameters (%(name)s),
--             0 CTE, <= 35 lines per query, <= 120 chars per line,
--             no COALESCE / NULLIF / JSON_OBJECT / REGEXP, no scalar subqueries.
-- Security: never embed real accounts, passwords, or tokens.

-- Q1: 来源联赛存在性独立核对（1 行表示存在，0 行表示不存在；用于严格区分 code=2 来源不存在与 code=0 data=[] 合法无赛程）
SELECT
    1 AS sport_id,
    l.league_id,
    l.league_name,
    l.league_full_name
FROM sporttery_football_league AS l
WHERE %(sport_id)s = 1
  AND l.league_id = %(league_id)s
UNION ALL
SELECT
    2 AS sport_id,
    l.league_id,
    l.league_name,
    l.league_full_name
FROM sporttery_basketball_league AS l
WHERE %(sport_id)s = 2
  AND l.league_id = %(league_id)s;

-- Q2: 足球来源赛程前后双段 Top 5 与合并升序独立预期（sport_id = 1）
-- 规则：match_time < now 取最近最多 5 场（倒序）；match_time >= now 取最早最多 5 场（升序）；
--       不按 sell_status / business_date / s_match_id / r_sporttery_basic_data 过滤；
--       match_time IS NULL 自然排除；主客队名不随 if_change 翻转；合并后按 matchTime ASC, matchId ASC。
(SELECT m.match_id AS matchId, m.match_no AS matchNo, l.league_name AS leagueName, m.match_time AS matchTime,
        CASE WHEN TRIM(h.team_full_name) != '' THEN h.team_full_name
             WHEN TRIM(h.team_name) != '' THEN h.team_name ELSE NULL END AS homeTeamName,
        CASE WHEN TRIM(a.team_full_name) != '' THEN a.team_full_name
             WHEN TRIM(a.team_name) != '' THEN a.team_name ELSE NULL END AS awayTeamName
 FROM sporttery_football_match AS m
 JOIN sporttery_football_league AS l ON l.league_id = m.league_id
 LEFT JOIN sporttery_football_team AS h ON h.team_id = m.home_team_id
 LEFT JOIN sporttery_football_team AS a ON a.team_id = m.away_team_id
 WHERE m.league_id = %(league_id)s AND m.match_time < %(now_shanghai)s
 ORDER BY m.match_time DESC, m.match_id DESC LIMIT 5)
UNION ALL
(SELECT m.match_id AS matchId, m.match_no AS matchNo, l.league_name AS leagueName, m.match_time AS matchTime,
        CASE WHEN TRIM(h.team_full_name) != '' THEN h.team_full_name
             WHEN TRIM(h.team_name) != '' THEN h.team_name ELSE NULL END AS homeTeamName,
        CASE WHEN TRIM(a.team_full_name) != '' THEN a.team_full_name
             WHEN TRIM(a.team_name) != '' THEN a.team_name ELSE NULL END AS awayTeamName
 FROM sporttery_football_match AS m
 JOIN sporttery_football_league AS l ON l.league_id = m.league_id
 LEFT JOIN sporttery_football_team AS h ON h.team_id = m.home_team_id
 LEFT JOIN sporttery_football_team AS a ON a.team_id = m.away_team_id
 WHERE m.league_id = %(league_id)s AND m.match_time >= %(now_shanghai)s
 ORDER BY m.match_time ASC, m.match_id ASC LIMIT 5)
ORDER BY matchTime ASC, matchId ASC;

-- Q3: 篮球来源赛程前后双段 Top 5 与合并升序独立预期（sport_id = 2，与 Q2 严格对称）
(SELECT m.match_id AS matchId, m.match_no AS matchNo, l.league_name AS leagueName, m.match_time AS matchTime,
        CASE WHEN TRIM(h.team_full_name) != '' THEN h.team_full_name
             WHEN TRIM(h.team_name) != '' THEN h.team_name ELSE NULL END AS homeTeamName,
        CASE WHEN TRIM(a.team_full_name) != '' THEN a.team_full_name
             WHEN TRIM(a.team_name) != '' THEN a.team_name ELSE NULL END AS awayTeamName
 FROM sporttery_basketball_match AS m
 JOIN sporttery_basketball_league AS l ON l.league_id = m.league_id
 LEFT JOIN sporttery_basketball_team AS h ON h.team_id = m.home_team_id
 LEFT JOIN sporttery_basketball_team AS a ON a.team_id = m.away_team_id
 WHERE m.league_id = %(league_id)s AND m.match_time < %(now_shanghai)s
 ORDER BY m.match_time DESC, m.match_id DESC LIMIT 5)
UNION ALL
(SELECT m.match_id AS matchId, m.match_no AS matchNo, l.league_name AS leagueName, m.match_time AS matchTime,
        CASE WHEN TRIM(h.team_full_name) != '' THEN h.team_full_name
             WHEN TRIM(h.team_name) != '' THEN h.team_name ELSE NULL END AS homeTeamName,
        CASE WHEN TRIM(a.team_full_name) != '' THEN a.team_full_name
             WHEN TRIM(a.team_name) != '' THEN a.team_name ELSE NULL END AS awayTeamName
 FROM sporttery_basketball_match AS m
 JOIN sporttery_basketball_league AS l ON l.league_id = m.league_id
 LEFT JOIN sporttery_basketball_team AS h ON h.team_id = m.home_team_id
 LEFT JOIN sporttery_basketball_team AS a ON a.team_id = m.away_team_id
 WHERE m.league_id = %(league_id)s AND m.match_time >= %(now_shanghai)s
 ORDER BY m.match_time ASC, m.match_id ASC LIMIT 5)
ORDER BY matchTime ASC, matchId ASC;

-- Q4: 获取上海时区（Asia/Shanghai，UTC+8）当前时间截点（不依赖数据库会话时区或 mysql.time_zone 表）
SELECT DATE_ADD(UTC_TIMESTAMP(), INTERVAL 8 HOUR) AS now_shanghai;

-- Q5a: 人工只读巡检快照 —— 足球来源表（联赛 / 赛程 / 球队）目标号段（TP 35 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT 'football_league' AS src, league_id AS id, league_name AS label, NULL AS ref_time, update_time
FROM sporttery_football_league WHERE league_id BETWEEN %(min_id)s AND %(max_id)s
UNION ALL
SELECT 'football_match' AS src, match_id AS id, match_no AS label, match_time AS ref_time, update_time
FROM sporttery_football_match WHERE match_id BETWEEN %(min_id)s AND %(max_id)s
UNION ALL
SELECT 'football_team' AS src, team_id AS id, team_name AS label, NULL AS ref_time, update_time
FROM sporttery_football_team WHERE team_id BETWEEN %(min_id)s AND %(max_id)s
ORDER BY src ASC, id ASC;

-- Q5b: 人工只读巡检快照 —— 篮球来源表（联赛 / 赛程 / 球队）目标号段（TP 35 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT 'basketball_league' AS src, league_id AS id, league_name AS label, NULL AS ref_time, update_time
FROM sporttery_basketball_league WHERE league_id BETWEEN %(min_id)s AND %(max_id)s
UNION ALL
SELECT 'basketball_match' AS src, match_id AS id, match_no AS label, match_time AS ref_time, update_time
FROM sporttery_basketball_match WHERE match_id BETWEEN %(min_id)s AND %(max_id)s
UNION ALL
SELECT 'basketball_team' AS src, team_id AS id, team_name AS label, NULL AS ref_time, update_time
FROM sporttery_basketball_team WHERE team_id BETWEEN %(min_id)s AND %(max_id)s
ORDER BY src ASC, id ASC;

-- Q5c: 人工只读巡检快照 —— 竞彩赛事匹配关系表目标号段（TP 35 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT relation_id, source_type, sport_id, sporttery_league_id, manual_competition_id, version, update_time
FROM r_sporttery_basic_data
WHERE sporttery_league_id BETWEEN %(min_id)s AND %(max_id)s
ORDER BY relation_id ASC;

-- Q5d: 人工只读巡检快照 —— 标准化比赛表目标号段（TP 35 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT match_id, sport_id, competition_id, status_id, replace_id, match_time, update_time
FROM s_match
WHERE match_id BETWEEN %(min_id)s AND %(max_id)s
ORDER BY match_id ASC;
