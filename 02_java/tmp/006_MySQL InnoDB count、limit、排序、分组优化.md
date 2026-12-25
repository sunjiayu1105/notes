# 006_MySQL InnoDB count、limit、排序、分组优化

## count优化

### count 流程（基于InnoDB存储引擎）

count是一个聚合函数，对于返回的结果集一行一行去判断统计，如果count括号里的不是null，那么累计值+1，否则不加，最后返回一个累计的总数。

假如 表product_new 总共数据505857条，但是有条product_img为null

```sql
SELECT count(*) FROM product_new;
```

返回结果：

![查询结果（第 1 页）](innodb-assets/13-01-01.png)

```sql
SELECT count(product_img) FROM product_new;
```

返回结果：

![查询结果（第 1 页）](innodb-assets/13-01-02.png)

### count括号统计字段选择

那么count括号里的参数应该是id、还是字段、还是1 、还是\*。

其实大家平时大部分用的是\*跟1 ，问题不会太大。1 是扫描到数据 扫描到了就固定返回一个1，肯定不为null，不会做null判断。

\*是整条数据，也进行了优化，因为整条数据肯定不会为null。所以也不需要去判断

然后，count(id）,主键id，肯定不为null，也不会去判断null,但是相对于count(1)来讲，要去解析ID.稍微慢点，但是也可以忽略不计。

继续，count(字段)，这个就有影响了

#### 字段是否有索引

首先，如果字段没有索引，就需要进行全表扫描，explain是all

比如：

```sql
EXPLAIN SELECT count(product_img) FROM product_new;
```

![查询结果（第 2 页）](innodb-assets/13-02-03.png)

#### 字段是否可为空

如果字段不为null，那么不需要进行null逻辑判断，如果可为空，则每天数据要进行非空判断

```sql
SELECT count(product_name) FROM product_new; -- name不为null，速度要比下面的语句快很多
SELECT count(product_img) FROM product_new; -- img可为null 速度要慢
```

总结：count(1)≈count(\*) > count(1)>count（字段） 字段是否有索引，是否是可为null，也会影响性能

## Limit优化

limit m，n ;其实去扫描m+n条数据，然后过滤掉前面的m条数据，当m越大，那么需要扫描的数据也就越多，性能也会越来越慢。

```sql
EXPLAIN SELECT * FROM product_new LIMIT 300000,10 -- 很慢很慢
EXPLAIN SELECT * FROM product_new ORDER BY id LIMIT 300000,10 -- 需要添加排序条件 就能走到id的索引
```

针对这种情况，有以下几种方案可以进行一定的优化。

1. 如果id是趋势递增的，那么每次查询都可以返回这次查询最大的ID，然后下次查询，加上大于 上次最大id的条件，这样会通过主键索引去扫描，并且扫描数量会少很多很多。因为只需要扫描where条件的数据

```sql
SELECT * FROM product_new WHERE id>300396 ORDER BY id LIMIT 10 -- 根据id查询，并且使用where过滤
```

2. 先limit出来主键ID，然后用主表跟查询出来的ID进行inner join 内连接，这样，也能一定上提速，因为减少了回表，查询ID只需要走聚集索引就行。

```sql
SELECT * FROM product_new INNER JOIN
(
    SELECT id FROM product_new ORDER BY id LIMIT 300000,10
) a
ON product_new.id=a.id
```

3. 当然，如果mysql级别优化不了了。我们也可以对分页数据进行缓存，比如Redis缓存，数据进行变动的时候，做好缓存依赖即可。

4. 因为越往后，一般用户行为触及不到，比如你去看淘宝，不会去翻后面几百页的数据，所以，业务层面也可以做一些让步，最多展示多少页。

## order by优化

官网介绍：<https://dev.mysql.com/doc/refman/8.0/en/order-by-optimization.html>

如果让orderby的字段走索引，那么排序流程直接可以在索引树完成，如果排序的字段不走索引，整个排序流程必须先把数据放到内存，在内存实现排序。这个内存的大小由sort_buffer_size配置,如果内存不够保存这个数据，那么就会启用磁盘的临时文件来进行排序。

```sql
SHOW variables LIKE '%max_length_for_sort_data%';
SHOW variables LIKE 'sort_buffer_size';
```

在内存排序也分为2种方式：

1. 全字段排序模式 需要查询的字段在max_length_for_sort_data放得下，就拿出所有字段放到内存 ，排序后返回

2. row_id排序模式 需要查询的字段在max_length_for_sort_data放不下，只拿主键ID与排序字段，排序后多一次回表（回主键索引拿其他字段） 然后返回

怎么判断是否orderby用到了索引？

如果输出Extra的列EXPLAIN不包含Using filesort，则使用索引如果输出Extra列 EXPLAIN包含 Using filesort，则不使用索引

### 以product_new表中建立联合索引（product_type, product_price）为例

#### 场景一：

where条件跟orderby 字段的联合索引，并且满足最左匹配原则，where条件得先匹配最左边条件

```sql
explain select * FROM product_new WHERE product_type=6 ORDER BY product_price;
```

结果

![查询结果（第 5 页）](innodb-assets/13-05-04.png)

我们发现能走到索引，因为先查询product_type=6的数据，接下来product_price的数据都是有序的，所以orderby的速度很快。

#### 场景二：

order by 的字段跟where的字段不是一个索引，会使order by 索引失效

```sql
explain select * FROM product_new WHERE product_count=6 ORDER BY product_price;
```

执行结果:

![查询结果（第 5 页）](innodb-assets/13-05-05.png)

#### 场景三：

order by 的字段跟where的字段不满足最左匹配原则，会使order by索引失效

```sql
explain select * FROM product_new ORDER BY product_price;
```

执行结果：

![查询结果（第 6 页）](innodb-assets/13-06-06.png)

#### 场景四：

order by 查询的字段别名跟orderby的字段一样

```sql
EXPLAIN SELECT ABS(product_price) as product_price FROM product_new WHERE product_type=6 ORDER BY product_price; -- 获取product_price的绝对值
```

执行结果：

![查询结果（第 6 页）](innodb-assets/13-06-07.png)

但是如果别名跟orderby不一样就会走索引

```sql
EXPLAIN SELECT ABS(product_price) as a FROM product_new WHERE product_type=6 ORDER BY product_price;
```

执行结果：

![查询结果（第 7 页）](innodb-assets/13-07-08.png)

#### 场景五：

order by 字段进行了函数运算

```sql
EXPLAIN SELECT * FROM product_new WHERE product_type=6 ORDER BY ABS(product_price);
```

执行结果：

![查询结果（第 7 页）](innodb-assets/13-07-09.png)

## group by优化

官网：<https://dev.mysql.com/doc/refman/8.0/en/group-by-optimization.html>

首先，我们来看下group by如果没有走到索引的实现流程

1. 会将符合条件的数据扫描后，放到一个临时表，并且这个临时表是根据group by的字段排序好的

2. 然后在临时表根据用户的聚合需求，比如是求count、sum,返回给用户相关结果

如下：

product_type 属于一个索引，product_count属于另外一个索引。会先通过product_type索引拿到结果，然后放入临时表中进行分组处理

```sql
EXPLAIN SELECT SUM(product_type), product_count FROM product_new WHERE product_type=6 GROUP BY product_count;
```

结果：Using temporary代表用到了临时表。

![查询结果（第 8 页）](innodb-assets/13-08-10.png)

但是如果group by写得够好，那么就可以避免创建临时表的逻辑，让直接通过索引来去group by。防止group by去创建临时表，有2种场景

### Loose Index Scan

松散索引，在 GROUP BY 语句中使用的索引包含所有查询的列，可以直接使用索引中的数据来执行分组操作，从而避免了访问表数据的开销，因此查询速度较快。

无需扫描满足条件的所有索引键即可返回结果（比如Min函数，只需要找到最小的即可，其他的不需要扫描 ）

如果松散索引扫描适用于查询，则EXPLAIN输出显示 Using index for group-by在 Extra列中。

我们来先看个例子。

#### 以product_new表中建立联合索引（product_type, product_price）为例

```sql
EXPLAIN SELECT product_type, MIN(product_price) FROM product_new GROUP BY product_type;
```

结果：

![查询结果（第 8 页）](innodb-assets/13-08-11.png)

但是，如果执行以下语句，就不会用到松散索引，因为product_count不属于索引树中

```sql
EXPLAIN SELECT product_type, MIN(product_count) FROM product_new GROUP BY product_type;
```

#### 官网说明

满足以下条件就有可能走到松散索引扫描：

1. 查询条件为range（范围查询）

2. 查询在单个表，因为索引树是表级别的，不能跨表建立索引。

3. group by用到的索引满足最左匹配原则

```sql
EXPLAIN SELECT product_price FROM product_new WHERE product_type>6 GROUP BY product_price; -- 不满足最左匹配
```

4. 选择列表中唯一使用的聚合函数（如果有的话）是MIN()和 MAX()，它们都引用同一列。该列必须在索引中，并且必须紧跟在 GROUP BY。

5. 索引建立的字段必须是完整的列值，不能是前缀索引

#### 官网实例

场景一：

idx(c1,c2,c3)假设表上 有一个索引 t1(c1,c2,c3,c4)。松散索引扫描访问方法可用于以下查询：

```sql
SELECT c1, c2 FROM t1 GROUP BY c1, c2;
SELECT DISTINCT c1, c2 FROM t1;
SELECT c1, MIN(c2) FROM t1 GROUP BY c1;
SELECT c1, c2 FROM t1 WHERE c1 < const GROUP BY c1, c2;
SELECT MAX(c3), MIN(c3), c1, c2 FROM t1 WHERE c2 > const GROUP BY c1, c2;
SELECT c2 FROM t1 WHERE c1 < const GROUP BY c1, c2;
SELECT c1, c2 FROM t1 WHERE c3 = const GROUP BY c1, c2;
```

场景二：

idx(c1,c2,c3)假设表上 有一个索引 t1(c1,c2,c3,c4)。松散索引扫描访问方法可用于以下查询：

```sql
SELECT COUNT(DISTINCT c1), SUM(DISTINCT c1) FROM t1;
SELECT COUNT(DISTINCT c1, c2), COUNT(DISTINCT c2, c1) FROM t1;
```

以下不适合用到松散索引

```sql
MIN()除了or 之外还有聚合函数 MAX()
SELECT c1, SUM(c2) FROM t1 GROUP BY c1;
```

子句中的列GROUP BY不构成索引的最左边前缀：

```sql
SELECT c1, c2 FROM t1 GROUP BY c2, c3;
```

查询指的是该部分之后的键的一部分 GROUP BY，并且与常量不相等：字段不在groupBy的字段中，但是需要select

```sql
SELECT c1, c3 FROM t1 GROUP BY c1, c2;
```

### Tight Index Scan

idx(c1,c2,c3)假设表上 有一个索引 t1(c1,c2,c3,c4)。以下查询不适用于前面描述的松散索引扫描访问方法，但仍适用于紧密索引扫描访问方法。（需要扫描满足条件的所有的key）

中存在间隙GROUP BY，但被条件覆盖c2 = 'a'：

```sql
SELECT c1, c2, c3 FROM t1 WHERE c2 = 'a' GROUP BY c1, c3;
```

不GROUP BY以密钥的第一部分开始，但有一个条件为该部分提供常量：

```sql
SELECT c1, c2, c3 FROM t1 WHERE c1 = 'a' GROUP BY c2, c3;
```
