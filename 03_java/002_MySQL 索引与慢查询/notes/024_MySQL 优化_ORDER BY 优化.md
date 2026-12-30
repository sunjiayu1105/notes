# 024_MySQL 优化_ORDER BY 优化

`ORDER BY` 优化主要从两个方面入手。

1. 优先利用索引的有序性，避免额外排序。
2. 如果无法避免额外排序，就减少参与排序的行数和单条排序记录占用的空间，并合理设置排序缓冲区大小。

最后，通过 `EXPLAIN` 查看 `Extra` 列是否出现 `Using filesort`，判断是否需要额外排序。

## 1 优先利用索引的有序性，避免额外排序

InnoDB 的 B+ 树索引按索引键有序排列。如果按索引顺序读取的记录已经满足 `ORDER BY` 的要求，MySQL 就可以省去额外排序。

假设 `product_new` 表有联合索引 `(product_type, product_price)`，两列均为升序。索引先按类型排列，同一类型内再按价格排列。

### 1.1 联合索引的前导列固定

```sql
EXPLAIN SELECT *
FROM product_new
WHERE product_type = 6
ORDER BY product_price;
```

查询只涉及类型为 6 的商品，这段索引范围内的记录已经按价格升序排列。MySQL 可以利用该索引避免额外排序，最终是否选用它，还取决于优化器对扫描、回表等成本的估算。

### 1.2 联合索引的前导列未固定

```sql
EXPLAIN SELECT *
FROM product_new
WHERE product_count = 6
ORDER BY product_price;
```

`product_count = 6` 限定了商品数量，符合条件的商品仍可能属于多个类型。

```sql
EXPLAIN SELECT *
FROM product_new
ORDER BY product_price;
```

第二条查询要对所有商品按价格排序。两条查询都没有把 `product_type` 固定为单个值，因此该联合索引只能保证各类型内部的价格有序，无法保证价格全局有序。

### 1.3 排序方向与索引方向

当两列都参与排序时，正向扫描该索引可以满足 `ORDER BY product_type ASC, product_price ASC`，反向扫描可以满足两列都按降序排列的要求。

如果要求 `ORDER BY product_type ASC, product_price DESC`，正向或反向扫描该索引都无法满足要求。对于这类高频查询，可以考虑建立 `(product_type ASC, product_price DESC)` 联合索引。

### 1.4 排序字段使用函数或表达式

```sql
EXPLAIN SELECT *
FROM product_new
WHERE product_type = 6
ORDER BY ABS(product_price);
```

这里按价格的绝对值排序，原联合索引按价格原值排列，无法直接提供表达式所需的顺序。

```sql
EXPLAIN SELECT ABS(product_price) AS product_price
FROM product_new
WHERE product_type = 6
ORDER BY product_price;
```

这里的 `ORDER BY product_price` 优先引用同名的查询列别名，实际仍按 `ABS(product_price)` 排序。

```sql
EXPLAIN SELECT ABS(product_price) AS a
FROM product_new
WHERE product_type = 6
ORDER BY product_price;
```

别名改为 `a` 后，`ORDER BY product_price` 引用表中的原始字段。此时可以利用联合索引按原价排序，返回的仍是绝对值。

## 2 无法避免额外排序时，降低 filesort 的开销

### 2.1 filesort 的排序原理

如果执行计划无法直接按要求的顺序读取记录，MySQL 会使用 `filesort` 额外排序。排序可以完全在内存中完成。如果排序缓冲区容纳不下需要保留的排序记录，MySQL 可以分批排序，把有序结果写入磁盘临时文件，再进行归并。

### 2.2 全字段排序和 rowid 排序

根据排序记录中保存的内容，`filesort` 主要有两种方式。

1. 全字段排序将排序键和查询所需的其他字段一起保存，排序后可以直接取出结果，避免再次回表。
2. rowid 排序只保存排序键和行标识。对于有显式主键的 InnoDB 表，排序后可以根据主键值回表获取其他字段。

全字段排序通常占用更多空间，rowid 排序则增加了回表开销。两种方式都可能使用磁盘临时文件。

在 MySQL 8.0.18 中，`max_length_for_sort_data` 是选择排序方式的因素之一。如果排序键和附加字段的预计总长度超过该阈值，就采用 rowid 排序。未超过阈值时，可以采用全字段排序。

```sql
SHOW VARIABLES LIKE 'max_length_for_sort_data';
```

### 2.3 减少参与排序的数据量

先用符合业务条件的 `WHERE` 子句过滤记录。如果只需要价格最低的 10 件商品，可以加上 `LIMIT 10`。MySQL 有机会在排序时只保留当前最小的 10 条记录，但仍可能需要扫描全部符合条件的记录。

### 2.4 减少单条排序记录占用的空间

只查询业务需要的字段，避免使用 `SELECT *`。例如，商品列表只展示名称和价格时，可以省去商品详情等大字段，减少全字段排序时需要携带的数据。

### 2.5 合理设置 sort_buffer_size

`sort_buffer_size` 控制单次排序可用的排序缓冲区大小上限。

```sql
SHOW VARIABLES LIKE 'sort_buffer_size';
```

如果频繁发生磁盘归并，可以先在当前会话中适当调大该值，对比查询耗时和归并次数。多个会话同时排序时会分别占用内存，调整全局值前要评估并发下的内存消耗。

## 3 如何通过 EXPLAIN 判断是否需要额外排序

查看上述单表查询执行计划中的 `Extra` 列。

1. 出现 `Using filesort`，表示需要额外排序。MySQL 仍可能使用索引过滤记录，排序也可能完全在内存中完成。
2. 未出现 `Using filesort`，表示无须额外排序，可能直接利用了索引的有序性。

![执行计划的 Extra 列同时显示 Using index 和 Using filesort](innodb-assets/13-07-09.png)

截图中的 `Using index` 表示查询所需的列可以从索引中取得，`Using filesort` 表示仍需额外排序。索引能覆盖查询所需的列，并不保证记录的顺序也满足 `ORDER BY`。

[MySQL 8.0 官方文档：ORDER BY 优化](https://dev.mysql.com/doc/refman/8.0/en/order-by-optimization.html) · [MySQL 8.0.18 排序源码](https://github.com/mysql/mysql-server/blob/mysql-8.0.18/sql/filesort.cc)
