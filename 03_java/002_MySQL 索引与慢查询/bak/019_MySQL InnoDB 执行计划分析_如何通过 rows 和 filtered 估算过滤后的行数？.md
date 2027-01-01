# 019_MySQL InnoDB 执行计划分析_如何通过 rows 和 filtered 估算过滤后的行数？

来源文档：[《12_MySQL InnoDB 执行计划分析》](<../sources/12_MySQL InnoDB 执行计划分析.md>)

我会先看 `rows`，了解 InnoDB 预计要扫描多少行，再看 `filtered`，了解其中预计有百分之多少能通过条件过滤。

例如，要查出数量为 6 且价格低于 55 的商品，返回它们的价格。

```sql
EXPLAIN SELECT product_price
FROM product_new
WHERE product_price < 55 AND product_count = 6;
```

![执行计划中 rows 为 515，filtered 为 8.88](../notes/innodb-assets/12-06-01.png)

图中 `type` 为 `ref`，表示通过索引做等值查找。`rows` 为 515，`filtered` 为 8.88，表示预计扫描 515 行，其中约 8.88% 能通过过滤，约 91.12% 会被过滤掉。

## 1 如何估算过滤后的行数

用预计扫描的行数乘以预计通过过滤的比例，就能估算过滤后剩余的行数，计算公式是 `rows × filtered / 100`。

按图中的数据计算，过滤后预计还剩 `515 × 8.88 / 100 ≈ 46` 行。
