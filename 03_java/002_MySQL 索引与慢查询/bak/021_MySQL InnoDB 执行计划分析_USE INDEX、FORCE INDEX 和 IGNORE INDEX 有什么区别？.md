# 021_MySQL InnoDB 执行计划分析_USE INDEX、FORCE INDEX 和 IGNORE INDEX 有什么区别？

来源文档：[《12_MySQL InnoDB 执行计划分析》](<../sources/12_MySQL InnoDB 执行计划分析.md>)

这三种索引提示都写在表名后面。区别在于，`USE INDEX` 限定候选索引，`FORCE INDEX` 进一步提高优化器对全表扫描的成本估计，`IGNORE INDEX` 则排除指定索引。

比如，查询商品类型编号大于 6 的记录，按商品数量分组，可以这样写。

```sql
EXPLAIN SELECT product_count
FROM product_new USE INDEX (idx_type_price)
WHERE product_type > 6
GROUP BY product_count;
```

- 使用 `USE INDEX (idx_type_price)` 时，优化器查找记录时只考虑这个索引，仍然可以选择全表扫描。
- 换成 `FORCE INDEX (idx_type_price)` 后，优化器会认为全表扫描的代价很高，只有指定索引无法用于查找时才考虑全表扫描。
- 换成 `IGNORE INDEX (idx_type_price)` 后，优化器会排除这个索引，仍可考虑其他索引。

我会看执行计划中的 `key` 来确认最终选用了哪个索引。手动限制索引可能让查询变慢，所以通常让优化器自行选择。

在 MySQL 8.0.18 中，这三种索引提示均受支持。官方文档提到的是未来计划弃用这些语法，8.0.18 尚未将它们标记为已弃用。[MySQL 索引提示文档](https://dev.mysql.com/doc/refman/8.0/en/index-hints.html)
