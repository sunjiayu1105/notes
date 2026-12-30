# 030_MySQL InnoDB 慢查查看以及优化

## 慢日志查询

很多人都知道sql语句要优化，但是往往线上的数据量或者环境情况跟测试以及本地是不一样的。有时候，有些语句明明很慢，但是可能还发现不了。我们不能纯靠人为的去查看我们sql的执行时间，我希望有个地方能看到我的慢查。

这个功能就是我们的慢日志查询：

官网介绍：<https://dev.mysql.com/doc/refman/8.0/en/slow-query-log.html>

慢速查询日志由执行时间超过 long_query_time几秒并且至少需要min_examined_row_limit检查行的 SQL 语句组成

所以，慢查有几个很重要的参数。

### 慢日志参数

#### slow_query_log开关

```sql
SELECT @@slow_query_log;
```

是否开启慢查：默认情况下是关闭的，我们可以通过

```sql
SET GLOBAL slow_query_log=1; -- 开启慢查
```

#### long_query_time慢时间

官网说明：<https://dev.mysql.com/doc/refman/8.0/en/server-system-variables.html#sysvar_long_query_time>

必须超过这个值才是慢查

```sql
SELECT @@long_query_time; -- 默认是10 单位s
SET GLOBAL long_query_time=1; -- 设置超过1s就算慢查
```

#### min_examined_row_limit检索数量

官网说明：<https://dev.mysql.com/doc/refman/8.0/en/server-system-variables.html#sysvar_min_examined_row_limit>

检索查询的数量的行如果低于这个值，不进入慢查。

```sql
SELECT @@min_examined_row_limit; -- 默认是 0
```

#### log_slow_admin_statements

慢查默认不包括管理语句，比如创建表、创建索引等等

```sql
SELECT @@log_slow_admin_statements
```

开启

```sql
SET GLOBAL log_slow_admin_statements=1;
```

#### log_queries_not_using_indexes

默认也不记录不使用索引的慢查，可以用log_queries_not_using_indexes来进行开启

```sql
SELECT @@log_queries_not_using_indexes;
```

开启：

```sql
SET @@GLOBAL.log_queries_not_using_indexes=1;
```

#### log_output

日志保存方式，FILE 或 TABLE， 也可以TABLE,FILE

或者NONE 代表禁用日志写入

table是将慢日志添加至表中，FILE是将慢日志添加至慢日志文件

```sql
SELECT @@log_output; -- 慢查存在哪里
SET GLOBAL log_output='table,file'; -- 比如我希望2边都保存
```

如果是file，那么保存的文件路径为slow_query_log_file

```sql
SELECT @@slow_query_log_file;
SET GLOBAL slow_query_log_file='/var/lib/mysql/huihui-slow.log';
```

如果是表，则保存在mysql.slow_log表中

假如，我去查询

```sql
SELECT * FROM product_new; -- 需要19s+
```

#### general_log

普通查询默认关闭 （不是慢查）

```sql
show variables like 'general_log';
set GLOBAL general_log=0;
```

普通查询储存地址：

```sql
SELECT @@general_log_file;
```

如果是保存在表中，则保存在mysql.general_log

我们发现在表里面的慢查好像是一些二进制的方式，那么有没有分析慢查的一些东西？

### 慢日志分析

#### 表分析

查询mysql.slow_log表，慢查在我们的慢查表中

![慢查询日志（第 4 页）](innodb-assets/14-04-01.png)

我们发现，sql_text是一些二进制，我们需要给他转码一下

```sql
SELECT *,CONVERT(sql_text using utf8) FROM slow_log
```

#### 文件分析

官网其实有提供分析慢查的指令，就是mysqldumpslow

官网地址：<https://dev.mysql.com/doc/refman/8.0/en/mysqldumpslow.html>

```text
[root@localhost mysql]# mysqldumpslow --help
Usage: mysqldumpslow [ OPTS... ] [ LOGS... ]
Parse and summarize the MySQL slow query log. Options are
  --verbose verbose
  --debug debug
  --help write this text to standard output
  -v verbose
  -d debug
  -s ORDER what to sort by (al, at, ar, c, l, r, t), 'at' is default -- 排字段
                 al: average lock time
                 ar: average rows sent
                 at: average query time
                  c: count
                  l: lock time
                  r: rows sent
                  t: query time
  -r reverse the sort order (largest last instead of first)
  -t NUM just show the top n queries -- 获取前几条
  -a don't abstract all numbers to N and strings to 'S'
  -n NUM abstract numbers with at least n digits within names
  -g PATTERN grep: only consider stmts that include this string
  -h HOSTNAME hostname of db server for *-slow.log filename (can be wildcard),
                default is '*', i.e. match all
  -i NAME name of server instance (if using mysql.server startup script)
  -l don't subtract lock time from total time
```

##### 查询（不需要进入shell客户端）

```text
[root@localhost mysql]# mysqldumpslow -s t -t 10 '/var/lib/mysql/localhost-slow.log'
Reading mysql slow query log from /var/lib/mysql/localhost-slow.log
Count: 1 Time=15.00s (15s) Lock=0.00s (0s) Rows=1.0 (1), root[root]@[192.168.8.23]
  SELECT SLEEP(N)
Count: 3 Time=0.63s (1s) Lock=0.00s (0s) Rows=61440.0 (184320), root[root]@[192.168.8.23]
  SELECT * from product WHERE product_price=N
Count: 1 Time=1.37s (1s) Lock=0.00s (0s) Rows=470016.0 (470016), root[root]@[192.168.8.129]
  SELECT * FROM product_new where product_price>N
Count: 13 Time=0.00s (0s) Lock=0.00s (0s) Rows=14.2 (184), root[root]@[192.168.8.23]
  SELECT QUERY_ID, SUM(DURATION) AS SUM_DURATION FROM INFORMATION_SCHEMA.PROFILING GROUP BY QUERY_ID
Count: 10 Time=0.00s (0s) Lock=0.00s (0s) Rows=0.0 (0), root[root]@[192.168.8.23]
  SELECT * FROM `slow_log` LIMIT N, N
Count: 1 Time=0.00s (0s) Lock=0.00s (0s) Rows=0.0 (0), root[root]@[192.168.8.23]
  SELECT trigger_name, event_manipulation, event_object_table, action_statement, action_timing, DEFINER FROM information_schema.triggers WHERE BINARY event_object_schema='S' AND BINARY event_object_table='S'
Died at /usr/bin/mysqldumpslow line 162, <> chunk 28.
```

我们就能很清晰的知道，我们的mysql实例有哪些是慢查，也可以根据自己的业务场景来定义自己到底多慢才算是慢查。

## Mysql优化

发现问题，我们去解决问题，我们发现有慢查询怎么办，肯定要想办法去优化，优化的方式有很多很多，主要分为以下几个方向： 并且官方也都告诉我们了。

官网地址： <https://dev.mysql.com/doc/refman/8.0/en/optimize-overview.html>

### 硬件层面优化

我们知道，Mysql性能最重要的瓶颈在磁盘的IO，所以硬件层面，最重要的其实就是磁盘。

1. 提高磁盘读写能力，可以用比较新型的磁盘

2. 减少寻址时间，可以横向扩展，将数据添加到不同的磁盘，每个磁盘数据的寻址通常1s 100次寻址，那么单个磁盘有限制，就多个磁盘寻址

当然，除了磁盘以外，cpu、内存以及带宽也是比较重要的因素

#### 增加服务器资源

部署主从、多主多从等集群

### 数据库层面优化

#### 表结构优化

##### 字段优化

1. 字段设计，字段设计其实我们平时在设计表的时候，学校里面可能告诉你，你要遵循三范式，什么不可分解、数据必须是和主键相关的、不能依赖另外的非主键值。

但是，我们在真实的项目场景中，要真正满足三范式是很难的，有时候我们为了性能，会有一定的冗余数据，用空间来换取我们的时间。空间与时间，需要大家找到一个平衡

2. 字段类型 尽可能使用最小的并且满足业务场景的数据类型，这样行数据占用的内存越小，索引树越矮，磁盘IO次数越低。同时尽量避免null字段出现，可以指定默认值，减少判断null的开销，因为有null的时候，索引需要对null进行单独处理

3. 是否有适当的行格式

##### 合适的存储引擎

Mysql支持不同的存储引擎，那么不同存储引擎的底层实现也是不一样，那么性能也不同。

比如默认的InnoDB存储引擎，支持事务，会优先保证数据的一致性。如果业务场景对数据的一致性不够高的话或者读多的场景，可以采用MyIsam或者memory的存储引擎。

##### 分库分表

分库分表分为横向拆分跟纵向拆分

横向拆分，就统一的业务表 数据量可能会很大，为了减少单表的压力，比如产品表 分为产品表1、2、3。

纵向拆分 则是业务相对独立的模块 单独拆分表。以及表字段过多的时候，会进行分表。

比如你们微服务拆分后，每个服务都会有独立的库或者独立的实例。

单表数据量过大的时候，会进行表拆分，这样查询的时候，速度就会快很多。

#### InnoDB存储引擎优化

由于不同的存储引擎实现原理不一样，所以不同的存储引擎的优化也都不一样，我们着重说下InnoDB存储引擎

##### innoDB架构优化

innoDB架构，其实整体就是操作数据，然后将数据同步到磁盘，然后中间加了个内存区间，并且保证了数据库的ACID模型。

那么从这些方面，我们可以尽可能的去减少跟磁盘交互，或者去牺牲一定的数据一致性来保证性能。

增加bufferpool大小

bufferpool我们知道是innodb里面缓存数据的内存区间，默认大小为128M，bufferpool越大，那么内存能放的数据越大，这样，查询数据去磁盘查询的次数也就越少。

```sql
mysql> SET GLOBAL innodb_buffer_pool_size=402653184; --可以设置innodb的bufferpool的大小
```

建议可以使用机器的50%-70%的内存

增加重做日志大小

##### 隔离级别优化

判断是否可以牺牲数据一致性采用性能更高的隔离级别，比如RC。
