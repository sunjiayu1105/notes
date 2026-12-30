# 016_MySQL InnoDB 执行计划分析_什么是执行计划？如何通过 EXPLAIN 分析执行计划？

执行计划是 MySQL 优化器为一条 SQL 选择的执行方案。它告诉我 MySQL 打算按什么顺序访问哪些表、怎么查找数据，以及是否需要额外排序或使用临时表。

我会在查询前加上 `EXPLAIN`，先看有哪些表参与查询，再看每张表怎么查、用哪个索引、预计读多少行，最后看有没有额外的排序或临时表。

## 1 如何读表格形式的执行计划

1. 看 `id`、`select_type` 和 `table`，弄清楚有几个查询块，每个查询块访问哪些表。
2. 看 `type`，判断每张表的访问方式，比如索引等值查找、索引范围扫描或全表扫描。
3. 看 `possible_keys`、`key`、`key_len` 和 `ref`，判断有哪些候选索引、选中了哪个索引、怎么用它查找数据。
4. 看 `rows` 和 `filtered`，估算每次访问要扫描多少行，过滤后还剩多少行。
5. 看 `Extra`，了解是否用到了覆盖索引、索引条件下推，是否需要额外排序或使用临时表。

如果涉及分区表，我还会看 `partitions`。比如，订单表按年份分区，查 2025 年的订单时，这一列只显示 `p2025`，就说明预计只访问这个分区。

## 2 如何区分查询块和表访问

一个 `SELECT` 和它所属的 `FROM`、`WHERE` 等子句构成一个查询块。一个查询块可以访问多张表，所以执行计划中的多行可能属于同一个查询块。优化器也可能把子查询合并到外层查询中。

我会先按 `id` 识别计划中的查询块，再结合 `select_type` 和 `table` 读出它们之间的关系。仅凭 `id` 的大小或行的位置，无法确定整条 SQL 的执行先后顺序。

## 3 如何从三行计划读出两个查询块

下面的内层查询按用户统计订单数，外层查询把统计结果与用户表关联，取出下过单的用户姓名和订单数。

```sql
EXPLAIN
SELECT u.name, d.order_count
FROM users AS u
JOIN (
    SELECT user_id, COUNT(*) AS order_count
    FROM orders
    GROUP BY user_id
) AS d ON d.user_id = u.id;
```

假设 `users.id` 是 `INT` 类型的主键，`orders.user_id` 的定义为 `INT NOT NULL`，并建有索引 `idx_user_id`。100 笔订单来自 20 个用户，用户表里都能查到对应记录。下面是模拟的 MySQL 8.0 执行计划。

| id | select_type | table | partitions | type | possible_keys | key | key_len | ref | rows | filtered | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | PRIMARY | `<derived2>` | NULL | ALL | NULL | NULL | NULL | NULL | 100 | 100.00 | NULL |
| 1 | PRIMARY | u | NULL | eq_ref | PRIMARY | PRIMARY | 4 | d.user_id | 1 | 100.00 | NULL |
| 2 | DERIVED | orders | NULL | index | idx_user_id | idx_user_id | 4 | NULL | 100 | 100.00 | Using index |

这三行对应两个查询块。

- 前两行的 `id` 都是 1，`select_type` 都是 `PRIMARY`，表示外层查询。它访问了派生表 `<derived2>` 和用户表 `u`。
- 第三行的 `id` 是 2，正好对应 `<derived2>` 里的 2。`DERIVED` 表示这个查询块负责生成派生表。它读取订单表 `orders`，按用户统计订单数，结果就是外层用到的 `d`。

作为对照，单独执行 `EXPLAIN SELECT * FROM users` 时，查询里没有子查询或 `UNION`，`select_type` 就是 `SIMPLE`。

## 4 如何把各行连起来

内层查询以 `index` 方式扫描 `idx_user_id`，预计读取 100 条索引记录。`Using index` 说明仅靠这个索引就能取得分组统计需要的数据。

外层查询以 `ALL` 方式扫描派生表 `d`。每读出一行，就用 `d.user_id` 到用户表按主键做一次 `eq_ref` 查找，最多匹配一行。

这里有两个 100，含义不同。订单表的 100 是预计扫描的订单数，派生表的 100 是预计读到的分组数。按题设，100 笔订单只会产生 20 个用户分组。

## 5 如何了解实际执行情况

普通 `EXPLAIN` 给出的是预估行数。要了解每一步实际执行了几次、返回了多少行、花了多长时间，我会用 MySQL 8.0.18 开始支持的 `EXPLAIN ANALYZE`。它会实际执行查询，并用树形结构展示结果。

在 [021](<./021_MySQL InnoDB 执行计划分析_如何通过 EXPLAIN ANALYZE 了解 SQL 的实际执行过程？.md>) 中，我会用同一组模拟数据对比预估行数和实际返回的行数。
