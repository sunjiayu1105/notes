# 020_MySQL 中 COUNT(＊)、COUNT(1)、COUNT(主键) 和 COUNT(字段) 有什么区别？

## 1 面试口述

以 MySQL 8.0 的 InnoDB 为例，这四种写法主要看两个方面。

第一，统计结果。`COUNT(*)` 统计符合条件的所有行。常量 1 和主键都不会为 NULL，所以 `COUNT(1)`、`COUNT(主键)` 和 `COUNT(*)` 结果相同。`COUNT(字段)` 只统计这个字段不为 NULL 的行。

第二，执行效率。InnoDB 对 `COUNT(*)` 和 `COUNT(1)` 的处理方式相同。对不带过滤和分组条件的简单行数统计，InnoDB 通常扫描最小的可用二级索引，没有二级索引时就扫描聚簇索引。

统计总行数时，我一般直接写 `COUNT(*)`。统计某个字段的非空值数量时，我会写 `COUNT(字段)`。具体开销要结合字段定义、索引和执行计划判断。

## 2 四种 COUNT 写法的统计结果

假设商品表 `product_new` 有 505857 行，主键为 `id`，只有一行的 `product_img` 为 NULL。

```sql
SELECT COUNT(*) FROM product_new;
SELECT COUNT(1) FROM product_new;
SELECT COUNT(id) FROM product_new;
SELECT COUNT(product_img) FROM product_new;
```

前三条都返回 505857。最后一条跳过图片字段为 NULL 的那行，返回 505856。空字符串也算一个非 NULL 值。

![COUNT(*) 统计全部 505857 行](innodb-assets/13-01-01.png)

![COUNT(product_img) 统计 505856 个非空值](innodb-assets/13-01-02.png)

## 3 为什么 InnoDB 需要扫描索引统计行数

InnoDB 通过多版本并发控制（MVCC）让不同事务读取各自可见的数据版本。比如一个事务刚插入并提交了一行，另一个事务按照之前建立的快照读取时，可能还看不到这一行。

因此，单个全表计数无法回答每个事务的精确行数。InnoDB 需要判断哪些记录对当前查询可见，再进行统计。

## 4 COUNT 的执行效率与索引选择

`COUNT(*)` 中的星号表示统计行数，无需读取每一列。对于可空字段，执行时还要判断值是否为 NULL。如果二级索引已包含这个字段，就有机会直接扫描该索引完成统计。

```sql
EXPLAIN SELECT COUNT(product_img) FROM product_new;
```

![示例计划中 type 为 ALL，key 为 NULL](innodb-assets/13-02-03.png)

图中的执行计划选择了全表扫描。`rows` 是预计检查的行数，不能用它代替统计结果。换一套索引或数据分布，执行计划也可能改变。
