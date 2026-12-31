# 018_MySQL InnoDB 执行计划分析_如何通过 EXPLAIN 判断索引使用情况？

来源文档：[《12_MySQL InnoDB 执行计划分析》](<../sources/12_MySQL InnoDB 执行计划分析.md>)

我会先看 `possible_keys` 和 `key`，确认有哪些候选索引、优化器最终选了哪个。再结合 `type`、`key_len` 和 `ref`，看 MySQL 怎么使用这个索引。

比如，商品表的 `product_price` 列上建了非唯一索引，下面的查询按价格等值筛选商品，只返回价格列。

```sql
EXPLAIN SELECT product_price FROM product_new WHERE product_price = 55;
```

## 1 优化器选了哪个索引

`possible_keys` 列出可用于查找匹配行的候选索引。如果这一列为 `NULL`，说明优化器没有找到可用于查找匹配行的相关索引。

价格索引出现在这一列，说明它可供选择。要确认优化器是否选用了它，还要看 `key` 中显示的索引名。

## 2 优化器怎么使用这个索引

如果 `key` 显示价格索引，`type` 为 `ref`，说明 MySQL 通过价格索引做等值查找。

`key_len` 表示使用的索引键长度。`ref` 这一列说明拿什么值和索引列比较。这个例子里，商品价格与常量 `55` 比较。
