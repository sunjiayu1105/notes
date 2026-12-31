# 020_MySQL InnoDB 执行计划分析_EXPLAIN 中的 Extra 有哪些常见信息？

来源文档：[《12_MySQL InnoDB 执行计划分析》](<../sources/12_MySQL InnoDB 执行计划分析.md>)

`Extra` 提供执行计划的补充信息。我通常分三类看，先看怎么取数和过滤，再看是否需要额外排序或临时表，最后看分组或跳跃扫描时如何利用索引。

下面用商品表举例。执行计划会受索引和数据分布影响，具体出现哪些标识，要看每条 SQL 的 `EXPLAIN` 结果。

## 1 取数与过滤

`Using index` 表示使用了覆盖索引，查询需要的数据都能从索引中取到。

```sql
EXPLAIN SELECT product_price FROM product_new
WHERE product_price = 55 AND product_type = 6;
```

`Using index condition` 表示使用了索引条件下推。比如，使用联合索引 `(product_type, product_price)` 按商品类型做范围扫描时，可以先在索引中判断价格是否为 55，再对符合条件的记录回表。

```sql
EXPLAIN SELECT * FROM product_new
WHERE product_price = 55 AND product_type < 6;
```

如果还有单独的价格索引，优化器也可能直接按价格查找，执行计划就可能不同。

`Using where` 表示还要用 `WHERE` 条件过滤扫描出来的数据。

```sql
EXPLAIN SELECT product_price FROM product_new
WHERE product_price < 55 AND product_count = 6;
```

## 2 额外排序与临时表

`Using filesort` 表示无法直接利用索引顺序满足排序要求，需要额外排序。

```sql
EXPLAIN SELECT * FROM product_new
WHERE product_type = 6 ORDER BY product_count;
```

`Using temporary` 表示使用了临时表，分组时可能出现这个标识。

```sql
EXPLAIN SELECT product_type, product_count FROM product_new
WHERE product_type = 6 GROUP BY product_count;
```

## 3 利用索引分组和跳跃扫描

`Using index for group-by` 表示利用索引进行分组。比如，按商品类型分组，查询每种商品的最低价格。

```sql
EXPLAIN SELECT product_type, MIN(product_price)
FROM product_new
WHERE product_type < 6
GROUP BY product_type;
```

`Using index for skip scan` 表示使用了索引跳跃扫描。比如，商品表有联合索引 `(product_type, product_price)`，没有单独的价格索引。下面两条查询分别按范围和等值筛选价格，都没有限定最左列 `product_type`，但查询需要的列都在联合索引中，两条查询都有可能使用跳跃扫描。实际是否使用，要看 `Extra` 中有没有 `Using index for skip scan`。

```sql
EXPLAIN SELECT product_price FROM product_new WHERE product_price < 55;
EXPLAIN SELECT product_price FROM product_new WHERE product_price = 55;
```

如果还有单独的价格索引，优化器也可能直接扫描价格索引。如果改成 `SELECT *`，而联合索引没有覆盖全部所需列，就不能用这个联合索引做跳跃扫描。
