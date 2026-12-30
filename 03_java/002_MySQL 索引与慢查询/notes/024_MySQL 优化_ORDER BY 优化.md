# 024_MySQL 优化_ORDER BY 优化

MySQL 执行 `ORDER BY` 时，可以按索引顺序读取数据，也可以通过 `filesort` 额外排序。优化时，我会先判断索引能否提供查询要求的顺序，再用 `EXPLAIN` 确认执行计划是否避免了额外排序。

## 1 ORDER BY 的执行原理

### 1.1 利用索引的有序性

如果索引顺序满足 `ORDER BY` 的要求，MySQL 可以按索引顺序读取数据，避免额外排序。

### 1.2 filesort 排序

如果索引顺序无法满足要求，或者优化器认为按索引顺序读取的成本更高，MySQL 就会执行额外的排序操作，也就是 `filesort`。根据排序记录中保存的内容，可以分为两种方式。

#### 1.2.1 全字段排序

排序记录中保存排序字段和查询需要返回的其他字段，排好序后就可以直接返回结果。

#### 1.2.2 rowid 排序

排序记录中只保存排序字段和行标识，排好序后再根据行标识获取其他字段。对于有主键的 InnoDB 表，行标识就是主键值。

这两种方式都可以在内存中排序。排序缓冲区的大小受 `sort_buffer_size` 限制，内存不足时可能借助磁盘临时文件进行外部排序。因此，看到 `filesort` 并不能断定排序使用了磁盘临时文件。

## 2 ORDER BY 的优化

以联合索引 `(product_type, product_price)` 为例。按价格排序时，我会先看查询是否把商品类型限定为一个值，再看排序用的是原始价格还是计算后的结果。

### 2.1 固定索引首列后按第二列排序

```sql
SELECT * FROM product_new
WHERE product_type = 6
ORDER BY product_price;
```

当 `product_type` 固定为 6 时，这部分记录已经按 `product_price` 排好序，可以利用该索引完成排序。

### 2.2 直接按索引第二列排序

```sql
SELECT * FROM product_new
ORDER BY product_price;
```

索引先按商品类型排序，再按价格排序。不同类型的商品放在一起时，价格无法保证全局有序，所以不能直接利用这个联合索引完成排序。

### 2.3 对排序字段进行函数运算

```sql
SELECT * FROM product_new
WHERE product_type = 6
ORDER BY ABS(product_price);
```

索引按原始价格排序，取绝对值后顺序可能改变，因此不能直接利用这个联合索引按绝对值排序。如果把 `ABS(product_price)` 的别名也设为 `product_price`，那么 `ORDER BY product_price` 引用的就是这个表达式，排序要求相同。

### 2.4 通过执行计划判断是否需要额外排序

即使索引可以提供所需的顺序，优化器也会根据成本决定是否采用它。可以查看 `EXPLAIN` 的 `Extra` 列。如果出现 `Using filesort`，说明需要额外排序。此时 MySQL 仍然可能使用索引过滤数据。
