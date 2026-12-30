# 019_MySQL InnoDB 执行计划分析_如何通过 rows 和 filtered 估算过滤后的行数？

我会用预计检查的行数，乘以预计通过过滤的比例。`rows` 表示每次访问这张表预计要检查多少行，`filtered` 表示其中有百分之多少能通过剩余条件。所以过滤后预计留下的行数约为 `rows × filtered / 100`。

## 1 单次访问能留下多少行

例如，要查出数量为 6 且价格低于 55 的商品，返回它们的价格。

```sql
EXPLAIN SELECT product_price
FROM product_new
WHERE product_price < 55 AND product_count = 6;
```

![执行计划中 type 为 ref，rows 为 515，filtered 为 8.88](innodb-assets/12-06-01.png)

先看 `rows`。MySQL 根据 `product_count = 6` 进行索引等值查找，预计要扫描 515 行。

再看 `filtered`。在这 515 行中，预计有 8.88% 满足 `product_price < 55`。

所以，过滤后预计还剩 `515 × 8.88 / 100 ≈ 46` 行。

## 2 多表连接时如何使用这个估算

假设采用嵌套循环连接，外层产生 10 行，每行都触发一次内层查找。如果内层每次预计检查 50 行，`filtered` 为 20，那么每次预计留下 `50 × 20 / 100 = 10` 行，10 次合计约 100 行。后面如果还有分组、去重或 `LIMIT`，最终返回的行数还可能更少。
