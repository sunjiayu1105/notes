# 028_MySQL 如何优化 ORDER BY 排序？

## 1 面试口述

优化 ORDER BY 时，我先看能否直接按索引顺序读取数据。如果还需要额外排序，就尽量减少参与排序的记录数和每条排序记录的大小。

比如查询某一类商品并按价格排序，可以考虑建立 `(product_type, product_price)` 联合索引。商品类型固定后，这一段索引里的商品已经按价格排好序。如果优化器选择按这个顺序扫描，就能省去额外排序。

最后我会查看 EXPLAIN 的 `key` 和 `Extra`，确认选了哪个索引、是否出现 `Using filesort`，再比较实际耗时。

## 2 ORDER BY 如何利用索引的有序性

假设商品表有升序联合索引 `idx_type_price (product_type, product_price)`。

```sql
EXPLAIN SELECT * FROM product_new
WHERE product_type = 6 ORDER BY product_price;
```

![固定类型后按价格读取，计划选择 idx_type_price](innodb-assets/13-05-04.png)

在这份计划中，MySQL 用类型定位到一段连续的记录，再按价格顺序读取。若需要大量回表，优化器也可能选择其他方案。

## 3 哪些情况下无法利用索引完成排序

### 3.1 不满足联合索引的排序顺序

```sql
EXPLAIN SELECT * FROM product_new
WHERE product_count = 6 ORDER BY product_price;

EXPLAIN SELECT * FROM product_new ORDER BY product_price;
```

![库存索引用于查询，价格需要额外排序](innodb-assets/13-05-05.png)

![跨商品类型按价格排序的计划](innodb-assets/13-06-06.png)

第一条查询的示例计划按库存查找，查到的商品还要按价格排序。第二条查询没有限定类型。比如类型 1 的价格为 10、90，类型 2 的价格为 20、80，按上述联合索引读取会得到 10、90、20、80，无法直接得到全局价格顺序。

如果另有以价格开头的索引，优化器还可以考虑按价格读取，再过滤库存。

### 3.2 排序字段使用函数或表达式

```sql
EXPLAIN SELECT ABS(product_price) AS product_price
FROM product_new WHERE product_type = 6 ORDER BY product_price;

EXPLAIN SELECT ABS(product_price) AS a
FROM product_new WHERE product_type = 6 ORDER BY product_price;
```

![同名别名使排序对象变为绝对值表达式](innodb-assets/13-06-07.png)

![改用别名 a 后按原始价格排序](innodb-assets/13-07-08.png)

第一条的 `ORDER BY` 引用了同名别名，实际按绝对值排序。第二条按原始价格排序，可以利用原索引的顺序。如果存在负价格，两条查询的结果顺序可能不同，改写前要先确认业务要求。

直接写出表达式也会遇到同样的问题。

```sql
EXPLAIN SELECT * FROM product_new
WHERE product_type = 6 ORDER BY ABS(product_price);
```

![按价格绝对值排序的示例计划](innodb-assets/13-07-09.png)

### 3.3 排序方向与索引顺序不匹配

两列都升序的索引可以正向读取，也可以反向读取。如果要求 `ORDER BY product_type ASC, product_price DESC`，单纯反向扫描会把两列的顺序一起反转。MySQL 8.0 中可以评估建立方向匹配的降序索引。

## 4 什么是 filesort

MySQL 需要额外进行排序时，会使用 filesort。排序数据能放进排序缓冲区时，可以在内存中完成。数据较多时，可能先把排好序的若干批数据写入临时文件，再合并结果。

我会先用过滤条件减少候选行，只返回需要的列。如果业务只要前十条，就加上 `LIMIT 10`，让优化器有机会减少排序工作量。缺少合适的索引时，仍可能需要检查所有候选行。

## 5 如何通过执行计划判断是否需要额外排序

在传统格式的 EXPLAIN 中，`Using filesort` 表示需要额外排序。它可以和 `Using index` 同时出现，例如前面的绝对值示例，索引已经覆盖查询列，但原始价格顺序无法满足表达式排序。

没有 `Using filesort` 时，还要结合 `key` 和排序条件判断原因，例如按主键等值查到至多一行时，也无需排序。

参考 [MySQL 8.0 ORDER BY 优化](https://dev.mysql.com/doc/refman/8.0/en/order-by-optimization.html)。
