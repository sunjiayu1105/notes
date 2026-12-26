# 029_MySQL 如何优化 GROUP BY 分组？

## 1 面试口述

优化 GROUP BY 时，我会先看能否让同一组的记录在索引中连续排列。这样 MySQL 可以按顺序处理每一组，减少使用临时表的开销。

比如有商品类型和价格的联合索引。求每一类商品的最低价时，如果满足松散索引扫描的条件，MySQL 可以只读取每组少量记录。换成统计每类商品的数量，就要逐条计数，但仍有机会按索引顺序完成分组，这就是紧凑索引扫描的典型场景。

## 2 GROUP BY 为什么可能需要临时表

假设有联合索引 `(product_type, product_price)`。按商品类型筛选后，记录按价格排列，相同库存量的记录可能分散在不同位置。

```sql
EXPLAIN SELECT SUM(product_type), product_count
FROM product_new WHERE product_type = 6 GROUP BY product_count;
```

![按库存量分组的示例计划出现 Using temporary](innodb-assets/13-08-10.png)

图中的计划使用内部临时表保存各组的聚合结果。MySQL 8.0 中，GROUP BY 不保证输出顺序。需要按库存量排序时，应显式写出 `ORDER BY product_count`。

## 3 松散索引扫描（Loose Index Scan）

### 3.1 实现原理

假设价格非空。索引中某一类商品的价格依次为 10、20、30。求最低价时，读到 10 就能确定这一组的结果，可以直接定位下一组，跳过 20 和 30。

### 3.2 适用条件

以单表 GROUP BY 配合 MIN 或 MAX 为例，常见要求如下。

- 分组列构成 B+ 树索引的最左前缀，索引保存完整列值。
- 聚合函数仅使用 MIN、MAX，且针对同一列，该列紧跟在分组列之后。
- 查询引用的其他索引列需要满足常量等值等限制。查询可以没有 WHERE 条件。

索引包含所有查询列只能说明查询可能被覆盖。能否跳过组内记录，还取决于分组方式和聚合函数。

### 3.3 SQL 示例

```sql
EXPLAIN SELECT product_type, MIN(product_price)
FROM product_new GROUP BY product_type;
```

![每类商品最低价的计划出现 Using index for group-by](innodb-assets/13-08-11.png)

如果改为求 `MIN(product_count)`，上述索引没有包含库存列，无法通过每组的价格顺序直接确定最低库存。

## 4 紧凑索引扫描（Tight Index Scan）

### 4.1 实现原理

紧凑索引扫描会读取选定范围内的全部索引项。相同类型的记录相邻，扫描过程中可以逐条累加，遇到新的类型时结束上一组的统计。

### 4.2 SQL 示例

```sql
EXPLAIN SELECT product_type, COUNT(*)
FROM product_new GROUP BY product_type;
```

假设某类商品有三条记录，只读取第一条就无法知道这一组有多少条。按联合索引扫描时，需要把三条都计入结果。

即使分组列前面还有其他索引列，只要前面的列被等值条件固定，也可能利用后续列的顺序。例如按价格统计类型 6 的商品数。

```sql
EXPLAIN SELECT product_price, COUNT(*)
FROM product_new WHERE product_type = 6 GROUP BY product_price;
```

## 5 两种索引扫描方式的区别

| 对比项 | 松散索引扫描 | 紧凑索引扫描 |
|---|---|---|
| 读取范围 | 可以跳过组内部分记录 | 逐条读取选定范围内的索引项 |
| 典型场景 | 每类最低价 | 每类商品数 |
| 主要收益 | 减少读取的索引项 | 利用已有顺序完成分组，减少临时表开销 |

## 6 如何通过执行计划验证优化效果

`Using index for group-by` 是判断松散索引扫描的重要信号。`Using temporary` 表示使用了内部临时表。单独出现 `Using index` 只能说明索引覆盖查询，无法据此确定采用了哪种分组方式。

我会结合实际选择的索引、扫描范围和聚合函数判断，并对比优化前后的结果、实际读取行数和耗时。

参考 [MySQL 8.0 GROUP BY 优化](https://dev.mysql.com/doc/refman/8.0/en/group-by-optimization.html)。
