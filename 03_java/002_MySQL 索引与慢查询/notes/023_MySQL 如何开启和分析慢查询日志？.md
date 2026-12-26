# 021_MySQL 如何开启和分析慢查询日志？

## 1 面试口述

排查慢 SQL 时，我会先确认 MySQL 的慢查询日志是否开启、记录阈值是多少、日志写到哪里。需要调整线上配置时，我会和 DBA 确认采集时段、阈值和日志量。

拿到日志后，我会按相同的 SQL 结构汇总，结合执行次数、总耗时和平均耗时确定优先级。再对比检查行数和返回行数，选取有代表性的参数查看执行计划。后续步骤见[如何排查慢 SQL 并验证优化效果？](<031_如何排查慢 SQL 并验证优化效果？.md>)。

## 2 什么是慢查询日志

慢查询日志记录符合条件的 SQL 及执行指标。以 MySQL 8.0 为例，开启日志并保留其他默认记录规则时，普通查询的执行时间要超过 `long_query_time`，检查行数还要达到 `min_examined_row_limit`。

例如，阈值分别设为 1 秒和 100 行时，一条执行了 2 秒但只检查了 10 行的普通查询，就会被行数门槛排除。

## 3 如何开启和配置慢查询日志

| 参数 | 默认值 | 作用 |
|---|---|---|
| `slow_query_log` | OFF | 控制慢查询日志开关 |
| `long_query_time` | 10 秒 | 执行时间阈值 |
| `min_examined_row_limit` | 0 | 最少检查行数 |
| `log_queries_not_using_indexes` | OFF | 允许额外记录未使用索引查找行的查询，即使耗时未超限 |
| `log_slow_admin_statements` | OFF | 允许记录符合条件的管理语句 |
| `log_output` | FILE | 输出到文件、表或两者，NONE 表示停止写入 |

即使 `log_queries_not_using_indexes` 关闭，未使用索引的查询只要满足正常的记录条件，仍会被记录。

以下为测试环境示例。先检查输出位置和当前阈值，再按需修改。

```sql
SELECT @@GLOBAL.slow_query_log, @@GLOBAL.log_output,
       @@GLOBAL.slow_query_log_file, @@SESSION.long_query_time,
       @@SESSION.min_examined_row_limit;

SET GLOBAL slow_query_log = ON;
-- 设置后续新连接的默认值
SET GLOBAL long_query_time = 1;
-- 调整当前连接，其他已有连接仍使用各自的会话值
SET SESSION long_query_time = 1;
```

## 4 如何查看慢查询日志

输出到 FILE 时，查看 `slow_query_log_file` 指定的文件。输出到 TABLE 时，可以查询 `mysql.slow_log`。

```sql
SELECT start_time, query_time, lock_time, rows_examined, rows_sent,
       CONVERT(sql_text USING utf8mb4) AS statement_text
FROM mysql.slow_log
ORDER BY start_time DESC
LIMIT 10;
```

![mysql.slow_log 表中的日志记录示例](innodb-assets/14-04-01.png)

| 指标 | 含义 |
|---|---|
| `Query_time` | SQL 执行耗时 |
| `Lock_time` | 获取锁的耗时 |
| `Rows_examined` | 服务层检查的行数 |
| `Rows_sent` | 返回给客户端的行数 |

如果一条明细查询检查了 100 万行却只返回 10 行，我会重点查看扫描范围。对于聚合查询，读取很多行后只返回一行可能正是统计所需。

## 5 如何使用 mysqldumpslow 分析慢查询日志

对文件日志，可以在命令行用 `mysqldumpslow` 将仅参数不同的相似 SQL 汇总。下面以示例路径为例，实际使用时替换为日志路径。

```bash
mysqldumpslow -s t -t 10 /var/lib/mysql/localhost-slow.log
```

`-s t` 按总查询时间排序，`-t 10` 取前十组。改用 `-s at` 可以看平均耗时，`-s c` 可以看执行次数。比如一条查询平均只需要 2 秒，但执行了 100 次，总耗时就超过了只执行一次的 15 秒查询。

参考 [MySQL 8.0 慢查询日志](https://dev.mysql.com/doc/refman/8.0/en/slow-query-log.html)和 [mysqldumpslow](https://dev.mysql.com/doc/refman/8.0/en/mysqldumpslow.html)。
