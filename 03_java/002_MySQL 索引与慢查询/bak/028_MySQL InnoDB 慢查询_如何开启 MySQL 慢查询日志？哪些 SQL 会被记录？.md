# 028_MySQL InnoDB 慢查询_如何开启 MySQL 慢查询日志？哪些 SQL 会被记录？

来源文档：[14_MySQL InnoDB慢查查看以及优化.md](<../sources/14_MySQL InnoDB慢查查看以及优化.md>)

MySQL 8.0 默认关闭慢查询日志。把 `slow_query_log` 设为 `ON` 就能开启，再通过 `log_output` 指定写入文件、表，或者同时写入两者。

开启后，默认只记录执行时间超过阈值、检查行数达到最低要求的普通查询。还可以通过两个开关扩大记录范围。

- `log_queries_not_using_indexes` 允许记录耗时未超过阈值、但没有使用索引查找数据行的查询。
- `log_slow_admin_statements` 允许记录符合慢查询条件的管理语句，比如创建索引。

## 1 如何开启慢查询日志？

线上环境的数据量和运行环境可能与开发、测试环境不同，仅靠人工观察容易遗漏慢查询，因此可以通过慢查询日志进行排查。

先查看日志开关、输出方式和文件路径。

```sql
SELECT @@GLOBAL.slow_query_log, @@GLOBAL.log_output,
       @@GLOBAL.slow_query_log_file;
```

`log_output` 决定日志写到哪里。

- `FILE`：写入文件，路径由 `slow_query_log_file` 指定。
- `TABLE`：写入 `mysql.slow_log` 表。
- `FILE,TABLE`：同时写入文件和表。
- `NONE`：即使开启慢查询日志，也不会写入查询记录。

例如，选择写入文件并开启慢查询日志。

```sql
SET GLOBAL log_output = 'FILE';
SET GLOBAL slow_query_log = ON;
```

## 2 默认记录哪些 SQL？

只开启慢查询日志，其他参数保持默认值时，普通查询要同时满足两个条件。

- 执行时间超过 `long_query_time`，默认值为 10 秒。
- 检查行数大于等于 `min_examined_row_limit`，默认值为 0 行。

由于默认的最低检查行数是 0，普通查询只要执行时间超过 10 秒就会被记录，无论是否使用了索引。

实际使用时，可以根据业务对响应时间的要求设置慢查询阈值。

例如，要把新连接的时间阈值调到 1 秒，可以修改全局默认值。已有连接仍使用各自的会话值。

```sql
SET GLOBAL long_query_time = 1;
```

## 3 如何扩大记录范围？

### 3.1 未使用索引查找数据行的查询

如果还想找出执行很快、但没有使用索引查找数据行的查询，可以开启 `log_queries_not_using_indexes`。这类查询可以不受时间阈值限制，但检查行数仍须达到 `min_examined_row_limit`。

```sql
SET GLOBAL log_queries_not_using_indexes = ON;
```

### 3.2 管理语句

默认情况下，即使 `CREATE INDEX` 执行了很久，慢查询日志也不会记录它。开启 `log_slow_admin_statements` 后，MySQL 才会对这类管理语句应用慢查询的记录条件。

```sql
SET GLOBAL log_slow_admin_statements = ON;
```

## 4 普通查询日志和慢查询日志有什么区别？

慢查询日志用于排查哪些 SQL 执行得慢。MySQL 在语句执行结束后，根据执行时间、检查行数等条件决定是否记录。

如果要排查客户端实际发送了哪些 SQL，可以查看普通查询日志（General Query Log）。它记录客户端的连接和断开事件，通常在收到 SQL 后、执行前就记录语句，不要求执行成功，也没有耗时门槛。

普通查询日志由 `general_log` 单独控制，默认关闭。由于日志量可能很大，通常只在排查问题时临时开启。

两种日志共用 `log_output`。普通查询日志写入文件时，路径由 `general_log_file` 指定；写入表时，保存在 `mysql.general_log` 中。

```sql
SELECT @@GLOBAL.general_log, @@GLOBAL.general_log_file;
SET GLOBAL general_log = ON;  -- 排查前开启
SET GLOBAL general_log = OFF; -- 排查后关闭
```
