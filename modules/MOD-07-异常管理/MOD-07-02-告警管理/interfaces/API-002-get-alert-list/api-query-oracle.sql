-- API-002: GET /data-backend/monitor (internal GET /monitor · listEventTask)
-- Status: awaiting-review (aligned with single-API liuyi flat-SQL style)
-- Convention: MySQL 8.0+ / PyMySQL parameterized queries (%(name)s or %s),
--             <= 1 CTE, <= 35 lines per query, no scalar subqueries,
--             no COALESCE/NULLIF/JSON_OBJECT/REGEXP, strictly read-only.
-- Security: never embed real accounts, passwords, or tokens.

-- Q1: 主干过滤、双口径动态排序与 1-based 分页定位（WHERE/ORDER BY/LIMIT 由测试代码按请求条件拼装）
-- 附加过滤片段按请求参数叠加：
--   eventTypeList   -> AND e.event_type IN (%s, ...)
--   taskType        -> AND t.task_type = %s
--   confirmResult   -> AND t.confirm_result = %s
--   taskStatus      -> AND t.task_status = %s
--   startTime       -> AND t.create_time >= %s
--   endTime         -> AND t.create_time <= %s
--   matchupUniqueNo -> AND EXISTS (SELECT 1 FROM bd_batch_matchup bm WHERE bm.match_id = m.match_id AND LOWER(bm.matchup_unique_no) LIKE CONCAT('%%', LOWER(%s), '%%'))
--   drawNo          -> AND EXISTS (SELECT 1 FROM bd_batch_matchup bm JOIN bd_game_draw gd ON bm.game_draw_id = gd.game_draw_id WHERE bm.match_id = m.match_id AND gd.draw_no LIKE CONCAT('%%', %s, '%%'))
--   changeType      -> AND EXISTS (SELECT 1 FROM task_operation_record tor WHERE tor.task_id = t.task_id AND tor.change_type = %s)
--   checkStatus = 1 -> AND EXISTS (SELECT 1 FROM event_match_check ec WHERE ec.check_source_id = t.event_id AND ec.check_type = 1 AND ec.check_status = 1 AND ec.create_account = %s)
--   checkStatus = 0 -> AND NOT EXISTS (SELECT 1 FROM event_match_check ec WHERE ec.check_source_id = t.event_id AND ec.check_type = 1 AND ec.create_account = %s)
-- 排序口径：
--   confirmResult IN (1, 2) -> ORDER BY t.confirm_time DESC, bbm.match_time ASC
--   confirmResult IS NULL OR 0 -> ORDER BY t.create_time DESC, bbm.match_time ASC
WITH bbm_time AS (
    SELECT match_id, MIN(match_time) match_time
    FROM bd_batch_matchup
    GROUP BY match_id
)
SELECT
    t.task_id,
    t.event_id,
    e.source_id AS match_id
FROM task AS t
JOIN s_event AS e ON e.event_id = t.event_id
JOIN s_match AS m ON m.match_id = e.source_id
JOIN bbm_time AS bbm ON bbm.match_id = m.match_id
WHERE e.source_type = 's_match.match_id'
  AND EXISTS (SELECT 1 FROM toto_account ta WHERE ta.account = t.create_account)
ORDER BY t.create_time DESC, bbm.match_time ASC
LIMIT %(page_size)s OFFSET %(page_offset)s;

-- Q2: 独立总条数核对（与 Q1 保持一致的 bbm_time 内连接与过滤条件，用于推导 meta.totalElements 与 totalPages）
WITH bbm_time AS (
    SELECT match_id
    FROM bd_batch_matchup
    GROUP BY match_id
)
SELECT COUNT(t.task_id) totalElements
FROM task AS t
JOIN s_event AS e ON e.event_id = t.event_id
JOIN s_match AS m ON m.match_id = e.source_id
JOIN bbm_time AS bbm ON bbm.match_id = m.match_id
WHERE e.source_type = 's_match.match_id'
  AND EXISTS (SELECT 1 FROM toto_account ta WHERE ta.account = t.create_account);

-- Q3: 单条任务主体 taskEntity 驼峰字段查询
SELECT
    t.create_time AS createTime,
    t.update_time AS updateTime,
    t.create_account AS createAccount,
    t.update_account AS updateAccount,
    t.task_id AS taskId,
    t.event_id AS eventId,
    t.task_name AS taskName,
    t.task_type AS taskType,
    t.task_role AS taskRole,
    t.confirm_result AS confirmResult,
    t.confirm_time AS confirmTime,
    t.task_status AS taskStatus,
    t.confirm_account AS confirmAccount,
    t.attribution_title AS attributionTitle,
    t.attribution_desc AS attributionDesc,
    t.task_remark AS taskRemark,
    t.task_detail AS taskDetail
FROM task AS t
WHERE t.task_id = %(task_id)s;

-- Q4: 单条事件主体 eventEntity 驼峰字段查询
SELECT
    e.create_time AS createTime,
    e.update_time AS updateTime,
    e.create_account AS createAccount,
    e.update_account AS updateAccount,
    e.event_id AS id,
    e.event_type AS eventType,
    e.event_level AS eventLevel,
    e.identity_data AS identityData,
    e.source_type AS sourceType,
    e.source_id AS sourceId,
    e.reason_title AS reasonTitle,
    e.reason_desc AS reasonDesc
FROM s_event AS e
WHERE e.event_id = %(event_id)s;

-- Q5: 单场赛程主干、官媒外链与 s_match 主客反向判定字段查询（取首条 bd_batch_matchup，编号与停售时间另由短查询按升序收集）
SELECT
    bm.match_id AS matchId,
    bm.sport_id AS sportId,
    ms.bd_short_name AS seasonBdShortName,
    ms.official_web AS officialWeb,
    ms.media_web_name_1 AS mediaWebName1,
    ms.media_web_1 AS mediaWeb1,
    ms.media_web_name_2 AS mediaWebName2,
    ms.media_web_2 AS mediaWeb2,
    ms.media_web_name_3 AS mediaWebName3,
    ms.media_web_3 AS mediaWeb3,
    bm.match_time AS matchTime,
    rh.season_bd_team_name AS homeSeasonBdTeamName,
    ra.season_bd_team_name AS awaySeasonBdTeamName,
    td.dict_desc AS statusDesc,
    bm.home_score_half AS homeScoreHalf,
    bm.away_score_half AS awayScoreHalf,
    bm.home_score AS homeScore,
    bm.away_score AS awayScore,
    th.official_web AS homeTeamOfficialWeb,
    ta.official_web AS awayTeamOfficialWeb,
    sm.home_team_id AS _sm_home_team_id,
    sm.bd_matchup_home_team_id AS _sm_bd_home_team_id
FROM bd_batch_matchup AS bm
JOIN s_match AS sm ON sm.match_id = bm.match_id
LEFT JOIN m_season AS ms ON ms.season_id = bm.manual_season_id
LEFT JOIN m_team AS th ON th.team_id = bm.home_team_id
LEFT JOIN m_team AS ta ON ta.team_id = bm.away_team_id
LEFT JOIN r_season_team AS rh ON rh.manual_season_id = bm.manual_season_id AND rh.manual_team_id = bm.home_team_id
LEFT JOIN r_season_team AS ra ON ra.manual_season_id = bm.manual_season_id AND ra.manual_team_id = bm.away_team_id
LEFT JOIN toto_dict AS td ON td.dict_key = 'match_status' AND td.dict_value = CAST((sm.status_id DIV 100) * 100 AS CHAR)
WHERE bm.match_id = %(match_id)s
ORDER BY bm.batch_matchup_id ASC;

-- Q6: 单事件全员核实明细 eventMatchCheckEntityList（仅 check_type=1，按核实时间倒序、ID倒序）
SELECT
    c.create_time AS createTime,
    c.update_time AS updateTime,
    c.create_account AS createAccount,
    c.update_account AS updateAccount,
    c.check_id AS checkId,
    c.check_type AS checkType,
    c.check_source_id AS checkSourceId,
    c.check_result AS checkResult,
    c.check_status AS checkStatus,
    c.check_channel AS checkChannel,
    c.check_time AS checkTime,
    c.change_info AS changeInfo,
    c.bd_matchup_home_team_id AS bdMatchupHomeTeamId,
    c.data_source_type AS dataSourceType
FROM event_match_check AS c
WHERE c.check_type = 1
  AND c.check_source_id = %(event_id)s
ORDER BY c.check_time DESC, c.check_id DESC;

-- Q7: 单事件变更处理记录明细 taskOperationRecordEntityList（按创建时间倒序、ID倒序）
SELECT
    r.create_time AS createTime,
    r.update_time AS updateTime,
    r.create_account AS createAccount,
    r.update_account AS updateAccount,
    r.operation_record_id AS operationRecordId,
    r.task_id AS taskId,
    r.event_id AS eventId,
    r.matchup_unique_no AS matchupUniqueNoList,
    r.match_id AS matchId,
    r.task_type AS taskType,
    r.change_type AS changeType,
    r.invalid_status AS invalidStatus,
    r.change_status AS changeStatus,
    r.submit_status AS submitStatus,
    r.change_info AS changeInfo,
    r.operation_account AS operationAccount,
    r.operation_time AS operationTime
FROM task_operation_record AS r
WHERE r.event_id = %(event_id)s
ORDER BY r.create_time DESC, r.operation_record_id DESC;

-- Q8: 只读基线快照对照（供 TP 46 验证连续查询前后 task/event_match_check 零修改）
SELECT task_id, event_id, confirm_result, confirm_time, attribution_desc, task_remark, update_time
FROM task
WHERE task_id BETWEEN %(min_task_id)s AND %(max_task_id)s
ORDER BY task_id ASC;
