# 005_MySQL InnoDB执行计划分析

## Explain执行计划

虽然之前课程我们讲了很多索引相关的原理知识，以及知道尽量让查询字段去走索引，什么情况下会使索引失效，不要去回表、要走覆盖索引等等，但是查询的执行计划不是你说走了就走了的，它是优化器来决定查询的这个操作怎么去执行。

所以，我们要去分析这个sql语句怎么走，一定要学着去看执行计划。

怎么看？很简单，explain加上你的语句就行。适用于 SELECT、DELETE、 INSERT、 REPLACE和 UPDATE语句。

我们去看一个查询的执行计划。

查询product_new表中product_price=55的数据，并且基于product_price创建了一个索引。

```sql
EXPLAIN select * FROM product_new where product_price=55;
```

我们看下输出字段：

官网：<https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain-output-columns>

| Column | JSON Name | Meaning |
| --- | --- | --- |
| [id](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_id) | select_id | The SELECT identifier |
| [select_type](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_select_type) | None | The SELECT type |
| [table](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_table) | table_name | The table for the output row |
| [partitions](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_partitions) | partitions | The matching partitions |
| [type](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_type) | access_type | The join type |
| [possible_keys](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_possible_keys) | possible_keys | The possible indexes to choose |
| [key](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_key) | key | The index actually chosen |
| [key_len](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_key_len) | key_length | The length of the chosen key |
| [ref](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_ref) | ref | The columns compared to the index |
| [rows](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_rows) | rows | Estimate of rows to be examined |
| [filtered](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_filtered) | filtered | Percentage of rows filtered by table condition |
| [Extra](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain_extra) | None | Additional information |

### select_type

查询类型

| select_type Value | JSON Name | Meaning |
| --- | --- | --- |
| SIMPLE | None | Simple SELECT (not using UNION or subqueries) |
| PRIMARY | None | Outermost SELECT |
| UNION | None | Second or later SELECT statement in a UNION |
| DEPENDENT UNION | dependent (true) | Second or later SELECT statement in a UNION, dependent on outer query |
| UNION RESULT | union_result | Result of a UNION. |
| SUBQUERY | None | First SELECT in subquery |
| DEPENDENT SUBQUERY | dependent (true) | First SELECT in subquery, dependent on outer query |
| DERIVED | None | Derived table |
| DEPENDENT DERIVED | dependent (true) | Derived table dependent on another table |
| MATERIALIZED | materialized_from_subquery | Materialized subquery |
| UNCACHEABLE SUBQUERY | cacheable (false) | A subquery for which the result cannot be cached and must be re-evaluated for each row of the outer query |
| UNCACHEABLE UNION | cacheable (false) | The second or later select in a UNION that belongs to an uncacheable subquery (see UNCACHEABLE SUBQUERY) |

### table

表名，也可以是子查询的表

### partitions

分区 查询语句要走哪些分区

分区官网：<https://dev.mysql.com/doc/refman/8.0/en/partitioning-info.html>

### type

连接类型

具体定义：<https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain-join-types>

system(特例const,系统表中只有1行)、const、eq_ref、ref、fulltext、ref_or_null、index_merge、unique_subquery、index_subquery、range、index、ALL

示例：

前提：product_price建立了索引

```sql
EXPLAIN select * FROM product_price WHERE id=1; -- const只有一个匹配行 并且id是主键 并且是跟常量检索 1就是常量
EXPLAIN select * FROM product_new,product_statistics WHERE product_new.id=product_statistics.id; -- 主键索引，非常量 比如组合查询 用到了主键或者唯一索引 eq_ref
EXPLAIN SELECT product_price FROM product_new WHERE product_price=55 -- ref 查询非唯一索引或主键的索引值 （查询多条的等值查询）
EXPLAIN select * FROM product_new WHERE id in (15,16); -- range 范围扫描
EXPLAIN SELECT product_price FROM product_new ORDER BY product_price; -- index类型 扫描索引树，因为product_price在索引树中能够找到,不需要全表扫描 比all相对来讲要快
EXPLAIN SELECT * FROM product_new ORDER BY product_price; -- all 虽然product_price是索引，但是查询的是*,数据在索引树没有，还是需要走全表扫描
```

我们最好要能达到range，如果达不到，要进行优化。

### possible_keys

可以选择的索引查询，如果为null则没有索引可以供选择。

### key

真正使用的索引

### key_len

使用的键的长度

### ref

索引引用关系

### rows

执行查询必须扫描的行数，对于InnoDB来讲，这个是个预估值，不是非常准确

### filtered

行数据过滤百分比

```sql
explain SELECT product_price FROM product_new WHERE product_price<55 AND product_count=6
```

结果：通过product_price<55索引扫描515的数据，但是要过滤掉92.12%的数据

![执行计划（第 6 页）](innodb-assets/12-06-01.png)

### Extra

官网描述：<https://dev.mysql.com/doc/refman/8.0/en/explain-output.html#explain-extra-information>

Using filesort: 排序没有走到索引

```sql
explain select * FROM product_new WHERE product_type=6 ORDER BY product_count;
```

Using index 在索引树中能遍历到想要的数据（覆盖索引）

```sql
explain SELECT product_price FROM product_new WHERE product_price=55 AND product_type=6;
```

Using index condition 索引条件下推

注意:需要删除price字段的单个索引，不然会走price索引

```sql
EXPLAIN SELECT * FROM product_new where product_price=55 and product_type<6 ;
```

Using index for group-by group by分组基于索引检索

```sql
EXPLAIN SELECT product_type, min(product_price) FROM product_new where product_type<6 GROUP BY product_type;
```

Using temporary 是否使用临时表，一般在 group by场景 比如先把数据从磁盘拿出来以后再groupby，再groupby会细讲

```sql
EXPLAIN SELECT product_type, product_count FROM product_new WHERE product_type=6 GROUP BY product_count;
```

Using where 扫描出来的数据需要进行where匹配

```sql
explain SELECT product_price FROM product_new WHERE product_price<55 AND product_count=6
```

Using index for skip scan 不一定要满足最左匹配 但是查询的数据必须是索引树中的列

注意:需要删除price字段的单个索引，不然会走price索引

```sql
explain SELECT product_price FROM product_new WHERE product_price<55 --
EXPLAIN SELECT product_price FROM product_new WHERE product_price=55 -- 都能走到跳跃索引，只有type跟price的联合索引 因为查询的是product_price 但是如果查询* 就不会走到跳跃索引
```

跳跃表扫描：<https://dev.mysql.com/doc/refman/8.0/en/range-optimization.html#range-access-skip-scan>

## 强制使用索引

你也可以强制使用、或者忽略索引： 但是会带来一定的性能问题，一般不要去指定,并且官网明确提出，以后是要废弃掉的。

<https://dev.mysql.com/doc/refman/8.0/en/index-hints.html>

```sql
EXPLAIN SELECT product_count FROM product_new USE INDEX (idx_type_price) WHERE product_type>6 GROUP BY product_count;
```
