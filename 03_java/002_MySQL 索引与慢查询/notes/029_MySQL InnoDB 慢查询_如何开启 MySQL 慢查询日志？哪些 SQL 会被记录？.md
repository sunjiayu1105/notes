# 029_MySQL InnoDB 慢查询_如何开启 MySQL 慢查询日志？哪些 SQL 会被记录？

MySQL 8.0 默认关闭慢查询日志。我会先确认日志开关和输出位置，再根据业务要求设置记录条件。

## 1 开启日志并确认输出位置

```sql
SELECT @@GLOBAL.slow_query_log, @@GLOBAL.log_output,
       @@GLOBAL.slow_query_log_file;
SET GLOBAL slow_query_log = ON;
```

`log_output` 默认是 `FILE`，日志文件路径由 `slow_query_log_file` 指定。设为 `TABLE` 时，日志写入 `mysql.slow_log` 表。也可以同时写入文件和表。如果设为 `NONE`，即使开启了慢查询日志也不会写入。

## 2 设置时间阈值和最小检查行数

开启日志后，如果其他配置保持默认值，普通查询要同时满足两个条件才会被记录。

- 执行时间超过 `long_query_time`，默认是 10 秒。
- 检查行数大于等于 `min_examined_row_limit`，默认是 0 行。

例如，要记录耗时超过 1 秒、至少检查了 100 行的普通查询，可以这样设置。

```sql
SET GLOBAL long_query_time = 1;
SET GLOBAL min_examined_row_limit = 100;
```

这两个全局默认值由新连接继承。如果要在当前连接中立即验证，还需要设置会话值。

```sql
SET SESSION long_query_time = 1;
SET SESSION min_examined_row_limit = 100;
```

## 3 未使用索引的查询和管理语句

默认情况下，无论普通查询是否使用索引，只要执行时间超过 `long_query_time`，且检查行数达到 `min_examined_row_limit`，就会被记录。

开启 `log_queries_not_using_indexes` 后，未使用索引查找数据行的查询，即使执行时间没有超过 `long_query_time`，只要满足最小检查行数等条件，也可能被记录。

默认情况下，慢查询日志不记录 `ALTER TABLE`、`CREATE INDEX` 等管理语句。开启 `log_slow_admin_statements` 后，符合记录条件的这类管理语句也会被记录。
