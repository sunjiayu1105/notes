# 025_MySQL 优化_GROUP BY 优化

`GROUP BY` 优化的核心思路是利用索引的有序性完成分组，避免使用临时表。

MySQL 主要有两种利用索引完成分组的方式。一种是松散索引扫描，可以跳过组内不需要的记录；另一种是紧密索引扫描，需要读取所有符合条件的索引记录。

## 1 GROUP BY 的执行原理

当 MySQL 无法直接利用索引顺序完成分组时，可能会使用临时表进行分组聚合。比如，按商品类型统计数量。

```sql
SELECT product_type, COUNT(*)
FROM product_new
GROUP BY product_type;
```

使用临时表逐行聚合时，每读到一条记录，就根据商品类型查找对应的分组。如果该分组还不存在，就插入一条记录，把计数初始化为 1。如果已经存在，就把计数加 1。扫描完成后，返回各组的统计结果。

如果 `EXPLAIN` 的 `Extra` 列出现 `Using temporary`，说明使用了临时表。MySQL 8.0 的 `GROUP BY` 不保证结果有序，需要指定顺序时要显式使用 `ORDER BY`。

## 2 松散索引扫描（Loose Index Scan）

松散索引扫描利用索引的有序性，只读取每组中需要的部分索引记录，就可以跳到下一组。假设有联合索引 `(product_type, product_price)`，现在要查询每种商品的最低价格。

```sql
SELECT product_type, MIN(product_price)
FROM product_new
GROUP BY product_type;
```

同一类型的商品按价格排列，所以找到每组最小的非空价格后，就可以跳过组内剩余记录。如果一组价格都是 `NULL`，该组的最小值就是 `NULL`。

对于带有 `GROUP BY` 的查询，使用松散索引扫描通常需要满足以下条件。

1. 查询只涉及一张表。
2. 分组字段构成索引的最左前缀。
3. 如果使用聚合函数，只能使用 `MIN()` 和 `MAX()`，并且都作用于同一列，该列在索引中紧跟分组字段。
4. 除分组字段和聚合函数使用的列外，查询引用的其他索引列要通过等值条件固定为常量。
5. 索引要包含完整列值，不能只索引列值的前缀。

对于上面的分组查询，如果 `EXPLAIN` 的 `Extra` 列出现 `Using index for group-by`，就说明使用了松散索引扫描。

## 3 紧密索引扫描（Tight Index Scan）

紧密索引扫描需要读取所有符合条件的索引记录。如果同一组的记录在扫描结果中连续出现，MySQL 就可以边扫描边聚合，避免使用临时表。

仍以联合索引 `(product_type, product_price)` 为例，这次要计算每种商品的价格总和。

```sql
SELECT product_type, SUM(product_price)
FROM product_new
GROUP BY product_type;
```

`SUM()` 需要读取每组中所有参与求和的价格，无法像求最小值那样跳过组内剩余记录。但同一类型的商品在索引中相邻，可以按顺序累加价格。商品类型发生变化时，就能得到上一组的总和。

如果分组字段在索引中不连续，还可以用等值条件固定中间的列。例如，表 `t1` 有联合索引 `(a, b, c)`。

```sql
SELECT a, c, COUNT(*)
FROM t1
WHERE b = 1
GROUP BY a, c;
```

由于 `b` 固定为 1，按索引顺序扫描时，符合条件的记录仍然按 `a、c` 有序排列，因此可以使用紧密索引扫描完成分组。
