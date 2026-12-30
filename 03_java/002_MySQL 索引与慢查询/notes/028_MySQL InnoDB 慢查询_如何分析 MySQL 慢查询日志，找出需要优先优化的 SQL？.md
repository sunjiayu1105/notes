# 028_MySQL InnoDB 慢查询_如何分析 MySQL 慢查询日志，找出需要优先优化的 SQL？

我会先看排查目标。如果是某个接口超时，我会优先找出超时发生时对应的慢 SQL。如果是降低数据库整体负载，我会按同一时段内同类 SQL 的累计耗时筛选，再结合业务影响确定优先级。

## 1 从日志文件找累计耗时高的 SQL

`mysqldumpslow` 会汇总整个输入文件。如果日志跨越多个时段，我会先提取目标时段内的完整日志记录。假设这些记录保存在 `/var/lib/mysql/huihui-slow.log`，就可以在操作系统命令行中这样查询。

```bash
mysqldumpslow -s t -t 10 /var/lib/mysql/huihui-slow.log
```

`-s t` 按累计查询耗时降序排列，工具默认扣除锁时间。`-t 10` 只显示前 10 组。

比如同一时段的日志里，一类 SQL 只出现 1 次，耗时 10 秒。另一类出现了 100 次，平均耗时 2 秒，累计耗时 200 秒。按累计耗时看，我会优先排查第二类。这里的次数只统计进入慢查询日志的记录。

## 2 从日志表找单次耗时长的 SQL

如果日志写入表，我会按故障时间段筛选日志记录，再按单次耗时降序排列。比如下面的 SQL 取出上午 10 点到 11 点之间记录的 10 条最耗时的查询。

```sql
SELECT
    start_time,
    query_time,
    lock_time,
    rows_examined,
    rows_sent,
    CONVERT(sql_text USING utf8mb4) AS sql_text
FROM mysql.slow_log
WHERE start_time >= '2026-12-01 10:00:00'
  AND start_time <  '2026-12-01 11:00:00'
ORDER BY query_time DESC
LIMIT 10;
```

## 3 判断下一步查什么

我会根据 SQL 内容和时间范围筛选出可能与故障相关的记录。如果需要定位到具体请求，再结合应用日志或链路追踪记录核实。

如果 `rows_examined` 远大于 `rows_sent`，我会看执行计划，检查扫描范围。如果 `lock_time` 较长，我会进一步查当时的锁等待情况。
