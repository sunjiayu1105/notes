# 020_MySQL InnoDB 执行计划分析_EXPLAIN 中的 Extra 有哪些常见信息？

`Extra` 补充说明 MySQL 执行查询时还做了哪些操作，一行里可以同时出现多个标识。我一般分三类看。第一类看怎么取数据、在哪里过滤，第二类看有没有额外排序或临时表，第三类看扫描索引时能跳过哪些记录。

## 1 取数与过滤

- `Using index` 表示用到了覆盖索引。查询需要的数据都能从索引中取到，通常可以省去回表。
- `Using index condition` 表示用了索引条件下推。InnoDB 先用二级索引里的字段判断下推的条件，只有符合条件的记录才需要回表。
- `Using where` 表示 MySQL Server 层还要对存储引擎返回的数据做条件过滤。

## 2 额外排序与临时表

如果索引顺序不能直接满足查询要求，我会关注是否需要额外排序。涉及分组、去重等操作时，还会看是否用到了临时表。

- `Using filesort` 表示 MySQL Server 层需要额外排序。排序可以在内存中完成，也可能借助磁盘临时文件。
- `Using temporary` 表示 MySQL 需要用内部临时表保存中间结果。比如，执行 `SELECT DISTINCT user_id FROM orders` 时，优化器可能选择用临时表对用户 ID 去重。临时表可以在内存中，也可能写入磁盘。

## 3 索引扫描

假设订单表有联合索引 `(status, amount)`，两列均非空，状态只有已付款和未付款两种。每种状态下，订单都按金额升序排列。

- `Using index for group-by` 表示利用索引分组或去重，每组只需读取少量索引记录。比如，执行 `SELECT status, MIN(amount) FROM orders GROUP BY status` 时，可以直接取每组的第一笔金额，再跳到下一组。
- `Using index for skip scan` 表示使用了索引跳跃扫描。MySQL 8.0.13 起支持这种访问方式。比如，执行 `SELECT status, amount FROM orders WHERE amount > 10000` 时，虽然没有指定状态，MySQL 仍可以枚举不同的状态，分别定位到每组中金额超过 1 万元的区间。

详见 [EXPLAIN 中七种常见 Extra 标识的 SQL 示例](<../tmp/020_EXPLAIN 中七种常见 Extra 标识的 SQL 示例.md>)。
