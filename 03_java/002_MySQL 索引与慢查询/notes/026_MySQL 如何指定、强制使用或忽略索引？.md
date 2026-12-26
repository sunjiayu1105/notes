# 032_MySQL 如何指定、强制使用或忽略索引？

## 1 面试口述

MySQL 可以在表名后面加索引提示，影响优化器选择索引。`USE INDEX` 限定候选索引，`FORCE INDEX` 还会让优化器把全表扫描的成本估得很高，`IGNORE INDEX` 则排除指定索引。

如果我怀疑优化器选错了索引，会先用相同参数对比默认计划和带提示的计划，再检查统计信息、数据分布和实际耗时。

## 2 USE INDEX：指定候选索引

假设商品表有联合索引 `idx_type_price (product_type, product_price)`。下面的写法将候选索引限定为这个联合索引，优化器仍可以选择全表扫描。

```sql
EXPLAIN SELECT product_count
FROM product_new USE INDEX (idx_type_price)
WHERE product_type > 6 GROUP BY product_count;
```

## 3 FORCE INDEX：强制使用索引

改用 `FORCE INDEX` 后，优化器会尽量使用指定索引。如果指定索引无法用于查找记录，仍可能全表扫描。

```sql
EXPLAIN SELECT product_count
FROM product_new FORCE INDEX (idx_type_price)
WHERE product_type > 6 GROUP BY product_count;
```

## 4 IGNORE INDEX：忽略指定索引

下面的查询排除了 `idx_type_price`，可以用来观察优化器会选择哪个替代方案。

```sql
EXPLAIN SELECT product_count
FROM product_new IGNORE INDEX (idx_type_price)
WHERE product_type > 6 GROUP BY product_count;
```

## 5 三种索引提示的区别

| 提示 | 候选索引 | 对全表扫描的影响 |
|---|---|---|
| `USE INDEX` | 仅考虑列出的索引 | 按正常成本比较 |
| `FORCE INDEX` | 仅考虑列出的索引 | 将全表扫描成本估得很高 |
| `IGNORE INDEX` | 排除列出的索引 | 按正常成本比较 |

MySQL 8.0.20 起提供了 `INDEX`、`NO_INDEX` 等索引级优化器提示，可分别替代相应的 `FORCE INDEX` 和 `IGNORE INDEX` 用法。官方计划在未来版本中逐步淘汰传统索引提示。

## 6 为什么不建议随意强制使用索引

假设最初只有 1% 的商品满足 `product_type > 6`，走联合索引再回表取库存可能很快。随着商品结构变化，如果 90% 的商品都满足条件，同样的计划就可能需要大量回表。

我会先去掉提示取得基准计划，再对照三种写法的 `key`、`type`、`rows` 和 `Extra`，并用多组有代表性的参数验证结果和耗时，避免只对某一组参数有效。

参考 [MySQL 8.0 索引提示](https://dev.mysql.com/doc/refman/8.0/en/index-hints.html)。
