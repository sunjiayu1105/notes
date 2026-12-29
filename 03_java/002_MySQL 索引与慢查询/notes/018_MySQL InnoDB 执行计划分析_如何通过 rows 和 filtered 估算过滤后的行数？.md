# 043_MySQL InnoDB 执行计划分析_如何通过 rows 和 filtered 估算过滤后的行数？

`rows` 表示优化器估算的每次访问该表需要检查的行数。`filtered` 表示优化器估算的经过表条件过滤后，剩余行数占检查行数的百分比。

通过 `rows × filtered / 100`，可以估算每次访问该表经过条件过滤后剩余的行数。

例如，查询商品价格低于 55 且数量为 6 的商品价格。

```sql
EXPLAIN SELECT product_price
FROM product_new
WHERE product_price < 55 AND product_count = 6;
```

![执行计划中 type 为 ref，rows 为 515，filtered 为 8.88](innodb-assets/12-06-01.png)

从执行计划可以看出，`type` 为 `ref`，`ref` 为 `const`。结合查询条件，MySQL 通过 `product_count = 6` 进行索引等值查找，预计检查 515 行数据，再根据 `product_price < 55` 进行过滤，预计保留 8.88% 的数据，即约 46 行。
