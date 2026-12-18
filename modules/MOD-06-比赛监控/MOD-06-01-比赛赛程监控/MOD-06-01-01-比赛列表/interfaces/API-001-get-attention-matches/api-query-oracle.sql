-- API-001: GET /data-backend/s-match/attention (internal GET /s-match/attention · getAttentionMatches)
-- Status: awaiting-review (aligned with single-API liuyi flat-SQL style and test_get_monitoring_list.py base)
-- Convention: MySQL 8.0+ / PyMySQL parameterized queries (%(name)s or %s),
--             0 CTEs, <= 35 lines per query, no scalar subqueries (SELECT ...) AS,
--             no COALESCE/NULLIF/JSON_OBJECT/REGEXP, strictly read-only.
-- Security: never embed real accounts, passwords, or tokens.

-- Q1: 当前奖期已开售正式版且未开奖比赛主干投影（Python 顶层 BASE_SQL 不含 WHERE / ORDER BY，函数内按 gameDrawId 拼装过滤与编号数值升序；保留 bb.is_final_version = 1 以暴露 §7.1 #1）
SELECT
    sm.match_id AS matchId,
    CAST(IF(TRIM(LEADING '0' FROM SUBSTRING_INDEX(SUBSTRING_INDEX(bm.matchup_unique_no, '-', 2), '-', -1)) = '', 0,
        CAST(TRIM(LEADING '0' FROM SUBSTRING_INDEX(SUBSTRING_INDEX(bm.matchup_unique_no, '-', 2), '-', -1)) AS UNSIGNED)) AS CHAR) AS matchNo,
    bm.matchup_unique_no AS matchupUniqueNo,
    sm.sport_id AS sportId,
    ms.bd_short_name AS seasonBdShortName,
    mc.short_name_zh AS competitionShortNameZh,
    bm.bd_round AS bdRound,
    sm.match_time AS matchTime,
    sm.season_id AS _season_id,
    bm.match_result_status AS _result_status,
    bm.home_team_id AS _bm_home_id,
    bm.away_team_id AS _bm_away_id,
    sm.home_team_id AS _sm_home_id,
    sm.away_team_id AS _sm_away_id
FROM bd_batch_matchup AS bm
JOIN bd_batch AS bb ON bb.batch_id = bm.batch_id
JOIN s_match AS sm ON sm.match_id = bm.match_id
LEFT JOIN m_season AS ms ON ms.season_id = bm.manual_season_id
LEFT JOIN m_competition AS mc ON mc.competition_id = bm.manual_competition_id
WHERE bb.game_draw_id = %(game_draw_id)s
  AND bb.is_final_version = 1
  AND bb.batch_sale_status = 1
  AND bm.matchup_unique_no IS NOT NULL
  AND (bm.game1200_matchup_no IS NOT NULL OR bm.game1270_matchup_no IS NOT NULL OR bm.game1260_matchup_no IS NOT NULL)
  AND sm.status_id NOT IN (1206, 1306, 1406, 1506, 1606)
ORDER BY CAST(TRIM(LEADING '0' FROM SUBSTRING_INDEX(SUBSTRING_INDEX(bm.matchup_unique_no, '-', 2), '-', -1)) AS UNSIGNED) ASC;

-- Q2: 查询当前登录用户对未确认比赛的赛果审核记录（check_type=2，每个用户对同一比赛至多 1 条记录且与 bd_batch_matchup 顺序一致）
SELECT
    emc.bd_matchup_home_team_id
FROM event_match_check AS emc
WHERE emc.check_type = 2
  AND emc.check_source_id = CAST(%(match_id)s AS CHAR)
  AND emc.create_account = %(account)s
ORDER BY emc.update_time DESC, emc.check_id DESC
LIMIT 1;

-- Q3: 按最终展示球队 ID 与标准比赛原赛季 ID（s_match.season_id）查询中文全称与北单全称（产品已确认监控页既有口径；r_season_team 缺失时自然返回 NULL）
SELECT
    mt.name_zh AS nameZh,
    rt.season_bd_team_name AS seasonBdTeamName
FROM m_team AS mt
LEFT JOIN r_season_team AS rt
    ON rt.manual_team_id = mt.team_id
   AND rt.manual_season_id = %(season_id)s
WHERE mt.team_id = %(team_id)s;

-- Q4: warningCount（未确认的比赛异常/数据异常任务）
SELECT COUNT(*)
FROM task AS t
JOIN s_event AS se ON t.event_id = se.event_id
WHERE se.source_id = %(match_id)s
  AND se.source_type = 's_match.match_id'
  AND se.event_type IN (1, 2)
  AND t.confirm_result = 0;

-- Q5: changeCount（待执行人工变更任务；与底座 SQL L931~L933 一致，排除系统自动任务）
SELECT COUNT(*)
FROM task AS t
JOIN s_event AS se ON t.event_id = se.event_id
WHERE se.source_id = %(match_id)s
  AND se.source_type = 's_match.match_id'
  AND se.event_type = 1
  AND t.confirm_result = 1
  AND t.task_status = 0
  AND EXISTS (
      SELECT 1 FROM toto_account AS ta WHERE ta.account = t.create_account
  );

-- Q6: preWarningCount（关联任务的预警事件）
SELECT COUNT(*)
FROM task AS t
JOIN s_event AS se ON t.event_id = se.event_id
WHERE se.source_id = %(match_id)s
  AND se.source_type = 's_match.match_id'
  AND se.event_type = 3;

-- Q7a: eventCount 第一步——获取最近一次比赛开售事件时间（按 $.eventName 定位，造数兼顾 reason_title）
SELECT MAX(se.create_time)
FROM s_event AS se
WHERE se.source_id = %(match_id)s
  AND JSON_UNQUOTE(JSON_EXTRACT(se.identity_data, '$.eventName')) = '比赛状态变更（开售）';

-- Q7b: eventCount 第二步——当 Q7a 返回非空开售时间时，统计开售后（>= opening_time）贝泰/纳米的结果与预警事件数
SELECT COUNT(*)
FROM s_event AS se
WHERE se.source_id = %(match_id)s
  AND se.event_type IN (1, 3)
  AND JSON_UNQUOTE(JSON_EXTRACT(se.identity_data, '$.sourceName')) IN ('贝泰', '纳米')
  AND se.create_time >= %(opening_time)s;

-- Q8: remarkCount（比赛监控备注 remark_type=3 全账号汇总条数）
SELECT COUNT(*)
FROM m_match_remark AS mr
WHERE mr.match_id = %(match_id)s
  AND mr.remark_type = 3;
