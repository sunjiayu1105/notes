# 025_MySQL 优化_GROUP BY 优化

`GROUP BY` 优化的核心是利用索引的有序性，避免使用临时表进行分组，并尽可能减少扫描的索引记录数。

MySQL 主要有两种利用索引进行分组的方式：

1. 松散索引扫描只需读取每组中的部分索引记录，就可以得到分组结果。
2. 紧密索引扫描需要读取扫描范围内的全部索引记录，但可以利用索引的有序性直接完成分组。

## 2 使用临时表分组的执行过程

如果使用临时表分组，MySQL 可以边扫描边聚合。以 `SUM()` 为例，首次遇到某个分组时，在临时表中插入一行并初始化该组的聚合值。再次遇到同一组时，更新这一行的聚合值。这个过程无需先把所有明细排好序。MySQL 8.0.18 中，如果要求结果有序，需要显式指定 `ORDER BY`。

例如，商品表 `product_new` 有联合索引 `idx_type_price(product_type, product_price)` 和单列索引 `idx_count(product_count)`。

```sql
EXPLAIN
SELECT SUM(product_type), product_count
FROM product_new
WHERE product_type = 6
GROUP BY product_count;
```

![按商品类型过滤后使用临时表分组](../sources/innodb-assets/13-08-10.png)

这次执行计划中，`key` 是 `idx_type_price`，说明 MySQL 用这个索引筛选商品类型。类型固定后，索引按价格排列，无法保证相同的 `product_count` 连续出现。这里的 `Extra` 显示 `Using temporary`，说明分组用到了临时表。

## 3 松散索引扫描（Loose Index Scan）

### 3.1 实现原理

以每种商品的最低价为例，联合索引先按商品类型排序，同一类型内再按价格排序。MySQL 可以定位到每组中最小的非空价格，然后跳到下一组，无需逐条比较组内所有价格。

覆盖索引说明查询所需的列都能从索引中取得。即使索引覆盖了查询，计算每组的 `SUM()` 时仍要读取每个参与求和的值。

### 3.2 适用条件

对于带 `GROUP BY` 的查询，主要检查以下条件：

1. 查询只涉及一张表，所需列由同一个有序索引覆盖，相关列按完整列值建立索引。
2. 分组列按索引顺序构成最左前缀。查询可以没有 `WHERE` 条件。
3. 如果使用聚合函数，只使用 `MIN()`、`MAX()` 或两者一起使用，且都作用于同一列。
4. 聚合列通常紧跟分组列。如果中间隔着其他索引列，MySQL 8.0.18 也允许用常量等值条件固定这些列。例如索引为 `(a, b, c)` 时，`WHERE b = 1 GROUP BY a` 有机会利用该索引求每组的 `MIN(c)`。查询引用的其他非分组索引列也有常量等值限制，聚合参数列除外。

### 3.3 示例

```sql
EXPLAIN
SELECT product_type, MIN(product_price)
FROM product_new
GROUP BY product_type;
```

![按商品类型求最低价的松散索引扫描](../sources/innodb-assets/13-08-11.png)

这里 `product_type` 是联合索引的第一列，`product_price` 紧随其后。截图中 `Extra` 显示 `Using index for group-by`，说明这次采用了松散索引扫描。

如果改为求 `MIN(product_count)`，`idx_type_price` 中没有 `product_count`，单列索引 `idx_count` 又缺少分组列，因此这两个索引都无法单独完成这次松散索引扫描。

## 4 紧密索引扫描（Tight Index Scan）

### 4.1 实现原理

MySQL 按索引顺序扫描，遇到同一组的记录就继续累加或计数，进入下一组时就能确定上一组的结果。即使是需要逐条处理的 `SUM()`、`COUNT(*)`，也有机会省去分组用的临时表。

### 4.2 适用条件

分组列可以直接构成索引的最左前缀。如果分组列之前或之间有缺少的索引列，可以用常量等值条件固定这些列，使符合条件的记录按分组列有序。

### 4.3 示例

对于第 2 节的查询，可以考虑建立联合索引 `(product_type, product_count)`。`product_type = 6` 固定了第一列，扫描这个类型的商品时，相同的 `product_count` 就会连续出现，MySQL 有机会直接按索引顺序分组。

再看分组列之间有缺口的情况。假设表 `t1` 有联合索引 `idx(c1, c2, c3)`。

```sql
EXPLAIN
SELECT c1, c3, COUNT(*)
FROM t1
WHERE c2 = 'a'
GROUP BY c1, c3;
```

过滤后，`c2` 只有一个值，剩下的记录按 `(c1, c3)` 有序。如果去掉这个条件，同一组 `(c1, c3)` 可能分散在不同的 `c2` 取值下。

最终要用 `EXPLAIN` 核对优化器选择的索引和 `Extra` 信息。对于第 2 节的查询，重点看是否选用了新索引，以及 `Using temporary` 是否消失。

参考资料：[MySQL 分组优化](https://dev.mysql.com/doc/refman/8.0/en/group-by-optimization.html) · [MySQL 8.0.18 松散索引扫描条件](https://github.com/mysql/mysql-server/blob/mysql-8.0.18/sql/opt_range.cc)
