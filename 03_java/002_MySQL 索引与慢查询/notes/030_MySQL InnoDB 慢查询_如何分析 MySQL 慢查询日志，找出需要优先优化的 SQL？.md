# 030_MySQL InnoDB 慢查询_如何分析 MySQL 慢查询日志，找出需要优先优化的 SQL？

我会先看排查目标。如果是某个接口超时，我会优先找出超时发生时对应的慢 SQL。如果是降低数据库整体负载，我会按同一时段内同类 SQL 的累计耗时筛选，再结合业务影响确定优先级。

## 1 从日志文件找累计耗时高的 SQL

如果目标是降低数据库整体负载，我会先筛选出目标时段内的慢查询记录，把结构相同、只有参数值不同的 SQL 归为一类。然后统计每类 SQL 的执行次数、平均耗时和累计耗时，按累计耗时降序排列。这里的统计只涵盖进入慢查询日志的记录。

比如，同一时段内，一类 SQL 只出现了 1 次，耗时 10 秒。另一类 SQL 出现了 100 次，平均耗时 2 秒，累计耗时 200 秒。在业务影响相近的情况下，我会优先排查第二类。

具体操作时，我会用 `mysqldumpslow` 汇总慢查询日志。这个工具会读取整个输入文件，所以如果日志跨越多个时段，我会先提取目标时段内的完整记录。假设这些记录保存在 `/var/lib/mysql/huihui-slow.log`，就可以在操作系统命令行中执行以下命令。

```bash
mysqldumpslow -s t -t 10 /var/lib/mysql/huihui-slow.log
```

`-s t` 按累计查询耗时降序排列，工具默认扣除锁时间。`-t 10` 只显示前 10 组。

## 2 从日志表找单次耗时长的 SQL

如果是排查某个接口超时的问题，我会先根据故障发生的时间和接口执行的 SQL，筛选出可能相关的慢查询记录，再按单次查询耗时降序排列，优先排查耗时较长的 SQL。要确认某条 SQL 是否属于这次超时请求，我会结合应用日志或链路追踪记录核实。

比如，订单详情接口执行的 SQL 是 `SELECT * FROM orders WHERE id = 123`，其中订单 ID 随请求变化。如果慢查询日志写入了表，我会按订单 ID 前面的固定文本做前缀匹配，从上午 10 点到 11 点之间记录的候选 SQL 中，取出耗时最长的 10 条。

```sql
SELECT
    start_time,
    query_time,
    CONVERT(sql_text USING utf8mb4) AS sql_text
FROM mysql.slow_log
WHERE start_time >= '2026-12-01 10:00:00'
  AND start_time <  '2026-12-01 11:00:00'
  AND CONVERT(sql_text USING utf8mb4) LIKE 'SELECT * FROM orders WHERE id = %'
ORDER BY query_time DESC
LIMIT 10;
```
