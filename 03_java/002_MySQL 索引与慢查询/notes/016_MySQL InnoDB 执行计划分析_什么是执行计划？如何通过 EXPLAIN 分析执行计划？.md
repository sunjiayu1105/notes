# 016_MySQL InnoDB 执行计划分析_什么是执行计划？如何通过 EXPLAIN 分析执行计划？

来源文档：[《12_MySQL InnoDB 执行计划分析》](<../sources/12_MySQL InnoDB 执行计划分析.md>)

执行计划是 MySQL 优化器为一条 SQL 选择的执行方案。在 SQL 前加上 `EXPLAIN`，就可以查看执行计划。

分析执行计划时，我主要关注五个方面：查询类型和涉及的表、数据访问方式、索引使用情况、预计扫描的行数和过滤比例，以及排序、临时表等额外操作。

`EXPLAIN` 适用于 `SELECT`、`DELETE`、`INSERT`、`REPLACE` 和 `UPDATE`。

比如，商品表 `product_new` 的 `product_price` 列上建了索引。要看查询价格为 55 的商品时，优化器会不会选用这个索引，可以这样写。

```sql
EXPLAIN SELECT * FROM product_new WHERE product_price = 55;
```

## 1 如何读执行计划

1. `id` 是 `SELECT` 的标识，`select_type` 表示查询类型，`table` 表示这一行对应的表，也可能是子查询生成的派生表。如果是分区表，还可以看 `partitions` 了解查询会访问哪些分区。
2. `type` 表示访问方式，比如索引等值查找、索引范围扫描或全表扫描。
3. `possible_keys` 列出候选索引，`key` 表示优化器实际选中的索引。要判断是否选中了商品价格索引，就看 `key`。再看 `key_len` 了解使用的索引键长度，看 `ref` 了解索引列和什么值比较。
4. `rows` 表示 InnoDB 预计要扫描的行数，`filtered` 表示预计能通过条件过滤的行数占比。
5. `Extra` 提供补充信息，比如是否使用覆盖索引、是否需要额外排序或使用临时表。

## 2 如何看 select_type

我会用 `select_type` 区分简单查询、外层查询、联合查询和子查询，再看有没有依赖外层查询或无法缓存结果等情况。

- `SIMPLE` 表示没有子查询或 `UNION` 的简单查询，比如上面的商品查询。`PRIMARY` 表示包含子查询或联合查询时最外层的 `SELECT`。
- `UNION` 表示 `UNION` 中第二个及后续的 `SELECT`，`UNION RESULT` 表示联合查询的结果。
- `SUBQUERY` 表示子查询中的第一个 `SELECT`，`DERIVED` 表示派生表，`MATERIALIZED` 表示物化的子查询。
- `DEPENDENT SUBQUERY` 和 `DEPENDENT UNION` 分别表示相应的子查询或联合查询分支依赖外层查询。`DEPENDENT DERIVED` 表示派生表依赖另一张表。
- `UNCACHEABLE SUBQUERY` 表示子查询结果无法缓存，需要针对外层查询的每一行重新计算。`UNCACHEABLE UNION` 表示这类子查询中 `UNION` 的第二个及后续的 `SELECT`。

## 3 JSON 格式中如何找到对应信息

- `id`、`table`、`type` 和 `key_len` 分别对应 `select_id`、`table_name`、`access_type` 和 `key_length`。
- `partitions`、`possible_keys`、`key`、`ref` 和 `filtered` 使用同名字段。单次扫描预计检查的行数 `rows` 对应 `rows_examined_per_scan`。
- `select_type` 和 `Extra` 都没有单一的对应字段。比如，联合查询结果看 `union_result`，物化子查询看 `materialized_from_subquery`，是否依赖外层查询看 `dependent`，能否缓存看 `cacheable`。
