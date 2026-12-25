# 003_MySQL InnoDB索引必问概念

## InnoDB索引的类型

我们先来看第一个概念，索引的类型。

上节课，我们讲了，为了去提升根据某个字段去查询的性能。每根据一个字段建立一个索引，都会基于这个字段的排序规则建立一个B+索引树。

而B+树为什么能提升我们的性能，是因为树节点数据有序的。来减少我去检索的数据量。

如果我一个表中有主键ID，它不需要去建立索引，查询也会非常快。

那是因为默认，我们就会基于主键ID去创建一个索引树，这个索引树的排序是根据主键来的。

这个基于主键ID建立的索引树，叫做Clustered Index，翻译过来是主键、聚集、聚簇索引。

每个InnoDB存储引擎表都会有并且只有一个Clustered Index索引树，默认以主键排序，如果没有主键，会用非空的唯一字段，非空的唯一字段也没有，就会用隐藏的row_id。

我们可以去看下官网：

<https://dev.mysql.com/doc/refman/8.0/en/innodb-index-types.html>

除了Clustered Index外，还有一个索引类型就是二级索引。除了Clustered Index以外，所有基于其他字段建立的索引树都是二级索引，可以基于一个字段，也可以基于多个字段联合建立二级索引。

二级索引为了空间考虑。不会去保存完整的行数据，而是只会有建立索引的字段以及Clustered Index的排序字段。

我们先来看基于一个字段建立的索引树。

还是以gp_teacher表举例，假如我建立了一个age的字段的索引。 以age排序建立索9++引树，后续根据age去查询的时候，就会快很多。

如果多个字段联合建立的索引树是怎么样的呢？ 因为我们在建立索引的时候，是可以去指定多个字段的。

逻辑是一样的，只不过排序规则是根据指定的字段顺序来排序的。假如我根据ab2个字段建立索引，索引树上会有a、b字段 还会有clustered index的排序字段。在索引树的排序规则是先根据a排序，如果a相等，再根据b排序。 很多人有个疑问，字符串的怎么排？字符串的也是能排的。

比如varchar，会先根据第一个字符，第一个字符相等再根据第二个字符，每个字符都有ASII码。

比如，我们还是gp_teacher为例，建立age name的联合索引。

<https://www.processon.com/view/link/658003ee5f968327aecdf2e7>

## 回表、覆盖索引

我们在来看回表以及覆盖索引的概念？

我们刚才讲了，InnoDB中的索引分为2种类型，一种是Clustered Index，一种是Secondary Indexes，Clustered Index每个InnoDB存储引擎的表都会默认有，叶子节点包含我们完整的行数据，而Secondary Indexes是用户自己根据字段去创建的，只会包含索引字段以及Clustered Index的排序字段。

还是刚才那个例子，我们基于teacher_age、teacher_name建立了索引树，这个索引树上，我们有字段id、teacher_age、teacher_name。

假如，我的sql语句

```sql
SELECT * FROM gp_teacher WHERE teacher_age=18;
```

首先，这个查询正常情况下能走到这个联合索引，因为我这个B+树第一个排序字段就是teacher_age。根据teacher_age查询 走索引树更快。

我们查询的是\*,但是索引树上，只有字段id、teacher_age、teacher_name。另外还有地址是没有的，这个地址字段只有在Clustered Index的叶子节点才会有，所以查询的话 需要通过Clustered Index的排序字段回到Clustered Index查询。

这个过程就叫做回表。

假如我查询的是

```sql
SELECT id、teacher_age、teacher_name FROM gp_teacher WHERE teacher_age=18;
```

这3个字段，在联合索引中都存在，不需要回表，这个场景叫做覆盖索引。

覆盖索引是只我查询的数据，在二级索引树中都覆盖到了，不需要回表去Clustered Index查询，通过减少回表来提升查询性能。

## 索引下推

还有个优化的概念，叫做索引下推。这是5.6之后新加的一个优化。

官网地址：<https://dev.mysql.com/doc/refman/8.0/en/index-condition-pushdown-optimization.html>

索引条件下推 (ICP) 是针对 MySQL 使用索引从表中检索行的情况的优化。如果没有 ICP，存储引擎会遍历索引以定位基表中的行，并将它们返回给MySQL 服务器，MySQL 服务器会评估这些WHERE行的条件。启用 ICP后，如果 WHERE仅使用索引中的列可以评估部分条件，则 MySQL 服务器会推送这部分条件WHERE条件下降到存储引擎。然后，存储引擎使用索引条目评估推送的索引条件，只有在满足条件时才会从表中读取行。ICP可以减少存储引擎必须访问基表的次数和MySQL服务器必须访问存储引擎的次数。

索引下推（Index Condition Pushdown），简称ICP，它的目的就是为了减少回表的次数以及server层跟存储层之间的数据交互。

把本来要在server层执行器里过滤的数据 移动到二级索引树。

生效场景：

1. 仅对二级索引生效。

2. 仅对InnoDB跟MyIsam生效

我们从下面的图来看它的作用。

地址：<https://www.processon.com/view/link/63903b1d079129558b8dc49b>

使用索引下推之前：

![索引下推前后的查询过程（第 5 页）](innodb-assets/10-05-01.png)

使用索引下推之后：

![索引下推前后的查询过程（第 5 页）](innodb-assets/10-05-02.png)

我们发现，原来需要回表的2条数据，由于在二级索引树中进行了判断过滤，只需要回表一条数据。

默认开启；但是也可以通过下面方法进行关闭开启：

```sql
SET optimizer_switch = 'index_condition_pushdown=off';
SET optimizer_switch = 'index_condition_pushdown=on';
```
