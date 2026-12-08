-- API-004: GET /data-backend/relations/sporttery/competition/match-preview
--          (internal GET /relations/sporttery/competition/match-preview · listStandardMatches)
-- Status: awaiting-review (strictly read-only independent SQL oracle; not executed)
-- Conventions:
--   * MySQL 8.0+ / PyMySQL named parameters (%(...)s).
--   * <= 1 CTE, <= 35 non-empty SQL lines per query, max line length <= 160.
--   * No SELECT *, no COALESCE/NULLIF/JSON_OBJECT/REGEXP, no scalar subqueries.
--   * %(now_shanghai)s is captured once at request start in Asia/Shanghai ("YYYY-MM-DD HH:MM:SS").
--   * Team names join strictly on raw s_match.home_team_id / away_team_id (never flipped by bd_matchup_home_team_id).
--   * Match status names reuse toto_dict (dict_key='s_match_status', 39 items verified; NULL/unmatched -> '未知状态').
-- Security: never embed real accounts, passwords, or tokens.

-- Q1: 校验目标标准化赛事存在且运动项目一致
-- 0 行 -> 预期业务错误 code=2（即使 s_match 存在残留 competition_id 也必须拒绝，不得返回 []）；
-- 1 行 -> 进入 Q2 计算预览结果（Q2 无行时返回 []）。
SELECT
    c.competition_id AS competitionId,
    c.sport_id AS sportId,
    c.short_name_zh AS competitionShortNameZh
FROM m_competition AS c
WHERE c.competition_id = %(manual_competition_id)s
  AND c.sport_id = %(sport_id)s;

-- Q2: 标准化赛事前后双段未置换 Top 5 比赛预览合并查询（1 个 CTE + 显式列名 UNION ALL）
-- 规则覆盖：replace_id IS NULL、SQL < / >= 自然排除 match_time IS NULL、
--           前段 (< now) 按 match_time DESC, match_id DESC LIMIT 5，
--           后段 (>= now) 按 match_time ASC, match_id ASC LIMIT 5，两侧独立限量不借额，
--           合并后按 matchTime ASC, matchId ASC 升序输出 10 个驼峰字段。
WITH base_matches AS (
    SELECT
        m.match_id AS matchId, c.short_name_zh AS competitionShortNameZh,
        m.match_stage AS matchStage, m.match_group AS matchGroup, m.match_round AS matchRound,
        m.match_time AS matchTime, th.name_zh AS homeTeamNameZh, ta.name_zh AS awayTeamNameZh,
        m.status_id AS matchStatusId, IF(td.dict_desc IS NULL, '未知状态', td.dict_desc) AS matchStatusName
    FROM s_match AS m
    JOIN m_competition AS c ON c.competition_id = m.competition_id
    LEFT JOIN m_team AS th ON th.team_id = m.home_team_id
    LEFT JOIN m_team AS ta ON ta.team_id = m.away_team_id
    LEFT JOIN toto_dict AS td ON td.dict_key = 's_match_status' AND td.dict_value = CAST(m.status_id AS CHAR)
    WHERE m.sport_id = %(sport_id)s AND m.competition_id = %(manual_competition_id)s
      AND c.sport_id = %(sport_id)s AND m.replace_id IS NULL
)
(
    SELECT matchId, competitionShortNameZh, matchStage, matchGroup, matchRound,
           matchTime, homeTeamNameZh, awayTeamNameZh, matchStatusId, matchStatusName
    FROM base_matches
    WHERE matchTime < %(now_shanghai)s
    ORDER BY matchTime DESC, matchId DESC LIMIT 5
)
UNION ALL
(
    SELECT matchId, competitionShortNameZh, matchStage, matchGroup, matchRound,
           matchTime, homeTeamNameZh, awayTeamNameZh, matchStatusId, matchStatusName
    FROM base_matches
    WHERE matchTime >= %(now_shanghai)s
    ORDER BY matchTime ASC, matchId ASC LIMIT 5
)
ORDER BY matchTime ASC, matchId ASC;

-- Q3: 实施前只读字典预检（确认 toto_dict s_match_status 精确为 39 项、不含 xx04，且 1600 为半角 '取消(未入稿)'）
SELECT
    d.dict_value AS statusId,
    d.dict_desc AS statusName
FROM toto_dict AS d
WHERE d.dict_key = 's_match_status'
ORDER BY CAST(d.dict_value AS UNSIGNED) ASC;

-- Q4a: 人工只读巡检快照（m_competition；TP 42 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT
    competition_id, sport_id, name_zh, short_name_zh, name_en,
    type, jc_short_name, ctzc_short_name, collect_match_flag, bd_betting_flag,
    update_time
FROM m_competition
WHERE competition_id BETWEEN %(min_id)s AND %(max_id)s
ORDER BY competition_id ASC;

-- Q4b: 人工只读巡检快照（s_match；TP 42 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT
    match_id, sport_id, competition_id, home_team_id, away_team_id,
    match_stage, match_group, match_round, status_id, match_time,
    replace_id, update_time
FROM s_match
WHERE match_id BETWEEN %(min_match_id)s AND %(max_match_id)s
ORDER BY match_id ASC;

-- Q4c: 人工只读巡检快照（m_team；TP 42 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT
    team_id, sport_id, name_zh, short_name_zh, name_en, update_time
FROM m_team
WHERE team_id BETWEEN %(min_id)s AND %(max_id)s
ORDER BY team_id ASC;

-- Q4d: 人工只读巡检快照（r_sporttery_basic_data；TP 42 已按无状态 GET 裁剪，脚本不单拆 repeat/read_only）
SELECT
    relation_id, source_type, sport_id, sporttery_league_id,
    manual_competition_id, version, update_time
FROM r_sporttery_basic_data
WHERE relation_id BETWEEN %(min_id)s AND %(max_id)s
ORDER BY relation_id ASC;
