# 022_MySQL EXPLAIN 执行计划有哪些重要字段？

## 1 面试口述

看 MySQL 的 EXPLAIN 执行计划，我通常先看 `possible_keys` 和 `key`，确认有哪些候选索引、优化器选了哪个。再看 `type` 判断访问方式，结合 `key_len` 和 `ref` 分析用了哪些索引列、拿什么值来查。

接着看 `rows` 和 `filtered`，估算要检查多少行、其中多少能通过剩余条件。最后看 `Extra`，判断有没有覆盖索引、索引下推、额外排序或临时表。

判断开销时还要考虑数据量和返回结果的规模。比如查询需要返回大部分记录，顺序扫描整张表有时比走二级索引再大量回表更省。

## 2 EXPLAIN 的基本使用

下面以 MySQL 8.0 的传统表格输出为例。假设商品表 `product_new` 的主键为 `id`，商品价格为 `product_price`，库存为 `product_count`。

```sql
EXPLAIN FORMAT=TRADITIONAL
SELECT product_price
FROM product_new
WHERE product_price < 55 AND product_count = 6;
```

![商品查询的执行计划，rows 为 515，filtered 为 8.88](innodb-assets/12-06-01.png)

普通 `EXPLAIN` 展示优化器的计划和估算值。需要核对实际耗时时，可参考[已建索引的慢 SQL 排查方法](<025_一条 SQL 已经建了索引却仍然很慢，你会怎样用执行计划排查？.md>)。

## 3 id、select_type、table 和 partitions

- `id` 标识查询块。同一查询块访问多张表时，可以出现多行相同的 `id`。
- `select_type` 说明查询块的角色。例如 `SIMPLE` 表示没有子查询或 UNION 的简单查询，`PRIMARY` 表示最外层查询，`DERIVED` 表示派生表对应的查询。
- `table` 表示当前访问的表、别名或中间结果。
- `partitions` 表示计划访问的分区，非分区表通常显示 NULL。

## 4 type：数据访问方式

| type | 含义 | 可能出现的场景 |
|---|---|---|
| `const` | 用常量定位，最多匹配一行 | 主键 `id = 1` |
| `eq_ref` | 对前面各表的每一行组合，最多匹配一行 | 用完整主键或唯一非空索引做等值关联 |
| `ref` | 按索引值等值查找，可能匹配多行 | 普通索引上查 `product_count = 6` |
| `range` | 扫描一个或多个索引区间 | `id BETWEEN 10 AND 20` |
| `index` | 全索引扫描 | 从覆盖索引读取全部商品价格 |
| `ALL` | 全表扫描 | 读取整张表的所有列 |

图中 `type` 为 `ref`。即使是等值查找，如果同一个值对应大量记录，也要考虑扫描和回表开销。

## 5 possible_keys 和 key：索引选择

`possible_keys` 列出可能用于定位记录的索引，`key` 表示优化器实际选用的索引。即使 `possible_keys` 为 NULL，优化器也可能选择扫描一个包含所有查询列的索引，此时 `key` 仍有值。

## 6 key_len：索引键长度

`key_len` 表示计划使用的索引键最大长度，单位是字节。例如联合索引 `(a, b)` 的两列都是 `INT NOT NULL`，每列占 4 字节。等值查找时，4 字节通常对应只用 `a` 定位，8 字节通常对应同时用 `a` 和 `b` 定位。

可空标记、变长字段的长度信息和字符集都会影响计算。还要结合具体条件判断哪些列用于定位，哪些列用于过滤。

## 7 ref：索引比较对象

`ref` 表示用什么值和索引列比较。图中的 `const` 表示常量。多表关联时，这里也可能显示另一张表的列名。这里的 `ref` 是列名，`type` 列里的 `ref` 则是一种访问方式。

## 8 rows 和 filtered：预计扫描行数及过滤比例

`rows` 表示每次访问该表预计检查的行数，`filtered` 表示其中预计通过剩余条件的百分比。

图中 `rows = 515`，`filtered = 8.88`。预计有 8.88% 的记录通过过滤，即 `515 × 8.88% ≈ 46` 行，预计淘汰 91.12%。实际行数要通过执行验证。

## 9 Extra：额外执行信息

### 9.1 常见取值

| Extra | 含义 |
|---|---|
| `Using index` | 索引覆盖了查询所需的列，通常可以避免回表 |
| `Using index condition` | 存储引擎在读取完整记录前判断下推的索引条件 |
| `Using where` | 需要用 WHERE 条件进一步过滤记录 |
| `Using filesort` | 需要[额外排序](<029_MySQL 如何优化 ORDER BY 排序？.md>)，仍然可能用索引查找记录 |
| `Using temporary` | 需要内部临时表，例如用于分组或去重 |
| `Using index for group-by` | 利用索引高效完成[分组或去重](<030_MySQL 如何优化 GROUP BY 分组？.md>)，通常只读每组少量记录 |
| `Using index for skip scan` | 使用[索引跳跃扫描](<022_什么是索引跳跃扫描？为什么不满足最左匹配原则也能使用联合索引？.md>)，按不同的前导列值分别扫描 |

### 9.2 Using index 和 Using index condition 的区别

`Using index` 关注能否直接从索引取齐所需列，详见[覆盖索引](<015_什么是回表？覆盖索引为什么能减少回表？.md>)。`Using index condition` 关注能否在回表之前排除部分记录，通过过滤的记录仍可能需要回表，详见[索引下推](<021_什么是索引下推？.md>)。

参考 [MySQL 8.0 EXPLAIN 输出字段](https://dev.mysql.com/doc/refman/8.0/en/explain-output.html)。
