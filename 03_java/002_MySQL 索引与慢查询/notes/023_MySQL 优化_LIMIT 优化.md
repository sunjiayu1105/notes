# 023_MySQL 优化_LIMIT 优化

MySQL 深分页主要有两种优化方式。如果业务允许连续翻页，可以采用基于主键的分页，避免扫描已翻过的记录。如果业务需要任意跳页，且原查询存在大量回表，可以采用延迟关联，减少回表次数。

## 1 深分页问题

`LIMIT m, n` 表示跳过前 m 条结果，再返回最多 n 条。实际扫描的记录数还取决于过滤条件和排序方式。

假设 `id` 是主键，按主键升序分页。

```sql
SELECT * FROM product_new ORDER BY id LIMIT 300000, 10;
```

在数据量充足的情况下，即使按主键索引顺序扫描，也要先跳过 300000 条记录，才能返回接下来的 10 条。偏移量越大，跳过这些记录的开销就越大。

## 2 基于主键分页

如果业务允许连续翻页，可以记录上一页最后一条记录的主键值。假设这个值是 300396，下一页就可以这样查。

```sql
SELECT * FROM product_new
WHERE id > 300396
ORDER BY id
LIMIT 10;
```

InnoDB 可以通过主键索引直接定位到大于 300396 的第一条记录，再按顺序取出最多 10 条，避免从头扫描。这种方式需要知道上一页的结束位置，无法直接跳转到任意页。

## 3 延迟关联

如果业务需要跳转到任意页，可以考虑用延迟关联减少回表。假设 `id` 是主键，表上有联合索引 `(product_type, id)`，查询还需要索引以外的字段。

```sql
SELECT * FROM product_new
WHERE product_type = 6
ORDER BY id
LIMIT 300000, 10;
```

如果优化器选择这个二级索引，逐条回表取出完整记录后再跳过前 300000 条，那么取到这一页的 10 条记录可能需要回表 300010 次。

可以先用覆盖索引查出当前页的主键，再关联原表取出完整记录。

```sql
SELECT p.*
FROM product_new AS p
INNER JOIN (
    SELECT id FROM product_new
    WHERE product_type = 6
    ORDER BY id
    LIMIT 300000, 10
) AS t ON p.id = t.id
ORDER BY p.id;
```

在这个执行计划下，子查询仍需扫描 300010 条二级索引记录，但外层只需根据 10 个主键获取完整记录。外层的 `ORDER BY` 保证最终结果按主键升序返回。
